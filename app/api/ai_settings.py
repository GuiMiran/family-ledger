# @spectra US-013
# @spectra OP-012
"""Read and change the family's permission to use AI; no provider is contacted."""
import uuid
from decimal import ROUND_CEILING, Decimal

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, StrictBool, StrictInt

from app.application import ai_budget, ai_settings
from app.core.auth import current_family, is_admin_session
from app.infrastructure.db.orm import Family


class SettingsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool
    notice_version: StrictInt | None = None


def dollars(micros: int) -> str:
    return format((Decimal(micros) / 1_000_000).quantize(Decimal("0.01"), ROUND_CEILING), ".2f")


def install_ai_settings_routes(api, database):
    def view(request, session, family_id):
        config = api.state.ai_config
        return {"available": config is not None,
                "enabled": config is not None and ai_settings.permitted(session, family_id),
                "can_enable": config is not None and is_admin_session(request),
                "notice_version": ai_settings.NOTICE_VERSION,
                "used_usd": dollars(ai_budget.committed(session, family_id)),
                "limit_usd": dollars(config.family_limit) if config else None}

    def require_family(session, family_id):
        if session.get(Family, family_id) is None:
            raise HTTPException(403, "Family is not provisioned")

    @api.get("/api/v1/ai/settings")
    def read(request: Request, family_id: uuid.UUID = Depends(current_family), session=Depends(database)):
        require_family(session, family_id)
        return view(request, session, family_id)

    @api.put("/api/v1/ai/settings")
    def write(body: SettingsRequest, request: Request, family_id: uuid.UUID = Depends(current_family),
              session=Depends(database)):
        # Anyone in the family may stop its data from leaving; only administration may allow it.
        if body.enabled and not is_admin_session(request):
            raise HTTPException(403, "Solo quien administra puede activar la IA.")
        if body.enabled and (api.state.ai_config is None or body.notice_version != ai_settings.NOTICE_VERSION):
            raise HTTPException(409, "La IA no está disponible o el aviso ha cambiado.")
        with session.begin():
            require_family(session, family_id)
            ai_settings.change(session, family_id, body.enabled)
            return view(request, session, family_id)
