# @spectra US-014
# @spectra OP-013
# @spectra US-016
# @spectra OP-016
"""Show the family what would leave for the AI, and send what it keeps."""
import uuid
from typing import Annotated

from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.application import ai_budget, ai_preview, ai_settings, ai_suggestions
from app.core.auth import current_family
from app.infrastructure.db.orm import Family


class SendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fingerprint: Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
    removed_items: list[uuid.UUID] = Field(default=[], max_length=ai_preview.MAX_ITEMS)
    removed_products: list[uuid.UUID] = Field(default=[], max_length=ai_preview.MAX_ITEMS * ai_preview.MAX_CANDIDATES)


REFUSALS = {
    ai_budget.AINotPermitted: (409, "La IA está apagada."),
    ai_preview.PreviewChanged: (409, "Los textos han cambiado. No se ha enviado nada."),
    ai_suggestions.NothingToSend: (409, "No queda ningún texto que enviar."),
    ai_suggestions.TooMuchText: (422, "Son demasiados textos juntos."),
    ai_budget.AIBusy: (423, "Ya hay una consulta en marcha."),
    ai_budget.AILimitReached: (429, "Se ha llegado al límite de este mes."),
    ai_suggestions.AIUnusable: (502, "La IA no ha dado una respuesta válida."),
    ai_suggestions.AIPaused: (503, "La IA no está disponible ahora."),
}


def install_ai_preview_routes(api, database):
    @api.post("/api/v1/product-suggestions")
    def send(body: SendRequest, family_id: uuid.UUID = Depends(current_family), session=Depends(database)):
        with session.begin():
            if session.get(Family, family_id) is None:
                raise HTTPException(403, "Family is not provisioned")
        try:
            if api.state.ai_suggester is None:
                raise ai_budget.AINotPermitted()
            return api.state.ai_suggester.ask(
                session, api.state.ai_config, family_id, body.fingerprint,
                removed_items=set(body.removed_items), removed_products=set(body.removed_products))
        except tuple(REFUSALS) as refused:
            raise HTTPException(*REFUSALS[type(refused)]) from None

    @api.post("/api/v1/product-suggestions/preview")
    def preview(family_id: uuid.UUID = Depends(current_family), session=Depends(database)):
        if session.get(Family, family_id) is None:
            raise HTTPException(403, "Family is not provisioned")
        if api.state.ai_config is None or not ai_settings.permitted(session, family_id):
            raise HTTPException(409, "La IA está apagada.")
        return ai_preview.build(session, family_id)
