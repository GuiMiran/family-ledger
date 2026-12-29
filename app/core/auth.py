# @spectra BR-007
# @spectra BR-016
"""Expiring family tokens and revocable device sessions kept in a private cookie."""
from datetime import datetime, timedelta, timezone
import uuid

import jwt
from fastapi import HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi import Depends
from app.application import family_access
from app.core.identity import ALIAS_QUARANTINE_FAMILY_ID

bearer = HTTPBearer(auto_error=False)
ISSUER = "family-ledger-admin"
AUDIENCE = "family-ledger"
SESSION_COOKIE = "__Host-family_session"


def issue_family_token(secret: str, family_id: uuid.UUID, hours: int = 8) -> str:
    if family_id == ALIAS_QUARANTINE_FAMILY_ID:
        raise ValueError("Reserved quarantine family cannot authenticate")
    if len(secret) < 32 or not 1 <= hours <= 24:
        raise ValueError("Use a JWT secret of at least 32 characters and a lifetime of 1–24 hours")
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(family_id), "family_id": str(family_id),
                       "iss": ISSUER, "aud": AUDIENCE, "iat": now,
                       "exp": now + timedelta(hours=hours)}, secret, algorithm="HS256")


def require_app_request(request: Request) -> None:
    """Another website cannot add this header, so it cannot use the cookie to change data."""
    if request.method not in {"GET", "HEAD"} and request.headers.get("x-family-ledger") != "app":
        raise HTTPException(403, "Request not sent by the app")


def cookie_member(request: Request):
    """Return (member, session) for this device, or None."""
    token = request.cookies.get(SESSION_COOKIE)
    if not token or request.app.state.sessions is None:
        return None
    with request.app.state.sessions() as session:
        return family_access.find_session(session, token, request.app.state.operator_link_sha256)


def is_admin_session(request: Request) -> bool:
    """The device of whoever administers this home; a Bearer token never does."""
    found = None if request.headers.get("authorization") else cookie_member(request)
    if found is None:
        return False
    with request.app.state.sessions() as session:
        return family_access.administers(session, found[0])


def is_operator_session(request: Request) -> bool:
    found = None if request.headers.get("authorization") else cookie_member(request)
    return found is not None and found[0].role == "operator"


def current_family(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> uuid.UUID:
    secret = request.app.state.jwt_secret
    if not secret or len(secret) < 32:
        raise HTTPException(503, "Family access is not configured")
    if not credentials and (found := cookie_member(request)):
        require_app_request(request)
        return found[0].family_id
    if not credentials:
        raise HTTPException(401, "Bearer token required", headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = jwt.decode(credentials.credentials, secret, algorithms=["HS256"],
                            issuer=ISSUER, audience=AUDIENCE,
                            options={"require": ["exp", "iat", "sub", "family_id", "iss", "aud"]})
        family_id = uuid.UUID(claims["family_id"])
        if family_id == ALIAS_QUARANTINE_FAMILY_ID:
            raise ValueError("Reserved identity")
        if claims["sub"] != str(family_id):
            raise ValueError("Invalid subject")
        return family_id
    except (jwt.PyJWTError, ValueError, TypeError, KeyError):
        raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"}) from None
