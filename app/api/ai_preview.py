# @spectra US-014
# @spectra OP-013
"""Show the family what would leave for the AI; there is no route that sends it."""
import uuid

from fastapi import Depends, HTTPException

from app.application import ai_preview, ai_settings
from app.core.auth import current_family
from app.infrastructure.db.orm import Family


def install_ai_preview_routes(api, database):
    @api.post("/api/v1/product-suggestions/preview")
    def preview(family_id: uuid.UUID = Depends(current_family), session=Depends(database)):
        if session.get(Family, family_id) is None:
            raise HTTPException(403, "Family is not provisioned")
        if api.state.ai_config is None or not ai_settings.permitted(session, family_id):
            raise HTTPException(409, "La IA está apagada.")
        return ai_preview.build(session, family_id)
