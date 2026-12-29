# @spectra OP-017
# @spectra OP-018
"""Warn about a repeated receipt and delete one, always inside the caller's household."""
import uuid
from datetime import date
from decimal import Decimal

from fastapi import Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.application.receipt_removal import remove_receipt, same_purchase
from app.core.auth import current_family
from app.infrastructure.db.orm import Family


def install_receipt_removal_routes(api, database):
    @api.get("/api/v1/receipt-duplicates")
    def duplicates(purchase_date: date, total_amount: Decimal = Query(ge=0, max_digits=10, decimal_places=2),
                   family_id: uuid.UUID = Depends(current_family), session: Session = Depends(database)):
        if session.get(Family, family_id) is None:
            raise HTTPException(403, "Family is not provisioned")
        return {"items": [{"id": str(row.id), "status": row.status, "products": len(row.lines)}
                          for row in same_purchase(session, family_id, purchase_date, total_amount)]}

    @api.delete("/api/v1/receipts/{receipt_id}", status_code=204)
    def delete_receipt(receipt_id: uuid.UUID, family_id: uuid.UUID = Depends(current_family),
                       session: Session = Depends(database)):
        with session.begin():
            if not remove_receipt(session, family_id, receipt_id):
                raise HTTPException(404, "Receipt not found")
        return Response(status_code=204)
