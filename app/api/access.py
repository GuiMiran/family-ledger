# @spectra BR-014
# @spectra BR-016
# @spectra OP-008
# @spectra OP-010
# @spectra OP-011
"""Private links exchanged for a revocable device session; no public enrollment."""
import hmac
import math
import os
import re
import threading
import time
import uuid
from collections import deque
from datetime import timezone
from fastapi import Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.application import family_access
from app.core.auth import SESSION_COOKIE, cookie_member, current_family, issue_family_token, require_app_request
from app.core.identity import ALIAS_QUARANTINE_FAMILY_ID

REJECTED = "La invitación no es válida o ha caducado."


class InvitationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    invitation: str = Field(min_length=32, max_length=128)


class PersonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(max_length=200)

    @field_validator("name")
    @classmethod
    def clean(cls, value):
        value = re.sub(r" +", " ", value).strip()
        if not 1 <= len(value) <= 60 or not value.isprintable():
            raise ValueError("Escribe un nombre de hasta 60 caracteres")
        return value


def person_view(member, devices):
    seen = member.last_seen_at
    if seen is not None and seen.tzinfo is None:  # SQLite returns naive UTC values
        seen = seen.replace(tzinfo=timezone.utc)
    return {"id": str(member.id), "name": member.name, "admin": member.role == "operator",
            "devices": devices, "last_seen_at": seen.isoformat() if seen else None}


def who(member):
    return {"name": member.name, "admin": member.role == "operator"}


def set_cookie(response, token):
    response.set_cookie(SESSION_COOKIE, token, max_age=family_access.SESSION_DAYS * 86400, path="/",
                        secure=True, httponly=True, samesite="strict")


def install_access_routes(api, database):
    # Configuration is operator-owned and loaded once; never accept a family ID from a client.
    digest = os.environ.get("FAMILY_INVITE_SHA256", "")
    try:
        target = uuid.UUID(os.environ.get("FAMILY_BOOTSTRAP_ID", ""))
        deadline = float(os.environ.get("FAMILY_INVITE_EXPIRES_AT", ""))
    except ValueError:
        target, deadline = None, 0
    signing = bool(api.state.jwt_secret) and len(api.state.jwt_secret) >= 32
    configured = bool(re.fullmatch(r"[0-9a-f]{64}", digest)) and math.isfinite(deadline) and target is not None and target != ALIAS_QUARANTINE_FAMILY_ID and signing
    api.state.operator_link_sha256 = digest if configured else None
    failures = deque(maxlen=20)
    lock = threading.Lock()

    @api.post("/api/v1/access/exchange")
    def exchange(body: InvitationRequest, request: Request, response: Response, session=Depends(database)):
        if not signing:
            raise HTTPException(503, "El acceso por invitación no está configurado.")
        now = time.time()
        with lock:
            while failures and failures[0] <= now - 60:
                failures.popleft()
            if len(failures) >= 20:
                raise HTTPException(429, "Espera un minuto antes de volver a intentarlo.", headers={"Retry-After": "60"})
        link = family_access.digest(body.invitation)
        with session.begin():
            answer = {}
            member = family_access.member_by_link(session, link)
            if member is None and not configured:
                raise HTTPException(503, "El acceso por invitación no está configurado.")
            if member is None and hmac.compare_digest(link, digest) and now < deadline:
                member = family_access.operator_member(session, target, digest)
                if member is not None:
                    answer = {"access_token": issue_family_token(api.state.jwt_secret, target, hours=8),
                              "token_type": "bearer", "expires_in": 28800}
            if member is None:
                with lock:
                    failures.append(now)
                raise HTTPException(401, REJECTED)
            token = family_access.open_session(session, member, request.cookies.get(SESSION_COOKIE))
            answer["member"] = who(member)
        set_cookie(response, token)
        return answer

    @api.get("/api/v1/access/session")
    def session_info(request: Request, response: Response, session=Depends(database)):
        found = cookie_member(request)
        if found is None:
            raise HTTPException(401, "No hay una sesión abierta en este dispositivo.")
        with session.begin():
            # The person may have been removed since the check: never recreate the session here.
            member = family_access.own_member(session, found[0].family_id, found[0].id)
            token = request.cookies[SESSION_COOKIE]
            if member is None or family_access.find_session(session, token, api.state.operator_link_sha256) is None:
                raise HTTPException(401, "No hay una sesión abierta en este dispositivo.")
            family_access.open_session(session, member, token)
            answer = {"member": who(member)}
        set_cookie(response, token)
        return answer

    @api.post("/api/v1/access/logout", status_code=204)
    def logout(request: Request, session=Depends(database)):
        require_app_request(request)
        with session.begin():
            family_access.close_device(session, request.cookies.get(SESSION_COOKIE, ""))
        response = Response(status_code=204)
        response.delete_cookie(SESSION_COOKIE, path="/", secure=True, httponly=True, samesite="strict")
        return response

    def admin_family(request: Request, family_id: uuid.UUID = Depends(current_family)) -> uuid.UUID:
        found = None if request.headers.get("authorization") else cookie_member(request)
        if found is None or found[0].role != "operator":
            raise HTTPException(403, "Solo quien administra puede gestionar los accesos.")
        return family_id

    def person(session, family_id, member_id):
        member = family_access.own_member(session, family_id, member_id)
        if member is None:
            raise HTTPException(404, "Esa persona ya no está en la lista.")
        if member.role == "operator":
            raise HTTPException(409, "El acceso de administración no se cambia desde aquí.")
        return member

    @api.get("/api/v1/access/members")
    def members(family_id: uuid.UUID = Depends(admin_family), session=Depends(database)):
        return {"members": [person_view(*row) for row in family_access.list_members(session, family_id)]}

    @api.post("/api/v1/access/members", status_code=201)
    def invite(body: PersonRequest, family_id: uuid.UUID = Depends(admin_family), session=Depends(database)):
        with session.begin():
            added = family_access.add_member(session, family_id, body.name)
            if added is None:
                raise HTTPException(409, "Ya hay 20 personas. Quita una para invitar a otra.")
            return {"member": person_view(added[0], 0), "invitation": added[1]}

    @api.post("/api/v1/access/members/{member_id}/link")
    def new_link(member_id: uuid.UUID, family_id: uuid.UUID = Depends(admin_family), session=Depends(database)):
        with session.begin():
            member = person(session, family_id, member_id)
            family_access.close_sessions(session, member)
            link = family_access.renew_link(member)
            return {"member": person_view(member, 0), "invitation": link}

    @api.delete("/api/v1/access/members/{member_id}", status_code=204)
    def remove(member_id: uuid.UUID, family_id: uuid.UUID = Depends(admin_family), session=Depends(database)):
        with session.begin():
            family_access.remove_member(session, person(session, family_id, member_id))
        return Response(status_code=204)
