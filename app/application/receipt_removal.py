# @spectra US-017
# @spectra BR-022
"""Remove one household receipt with everything that was derived from it."""
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.infrastructure.db.orm import (
    Family, InventoryEntry, NormalizationReview, ProductPriceHistory, Receipt, ReceiptEvent, ReceiptSubmission)


def same_purchase(session: Session, family_id: uuid.UUID, purchase_date: date, total: Decimal) -> list[Receipt]:
    return list(session.scalars(select(Receipt).where(
        Receipt.family_id == family_id, Receipt.purchase_date == purchase_date, Receipt.total_amount == total)
        .order_by(Receipt.created_at, Receipt.id).limit(10)))


def remove_receipt(session: Session, family_id: uuid.UUID, receipt_id: uuid.UUID) -> bool:
    """Runs in the caller's transaction. Learned product names are kept."""
    # Same lock and order as product answers, which also touch lines, stock and prices.
    session.execute(select(Family.id).where(Family.id == family_id).with_for_update(key_share=True))
    receipt = session.scalar(select(Receipt).where(
        Receipt.id == receipt_id, Receipt.family_id == family_id).with_for_update())
    if receipt is None:
        return False
    lines = [line.id for line in receipt.lines]
    removed: list[uuid.UUID] = []
    for line in receipt.lines:
        if line.product_id is None or line.unit_price is None or receipt.purchase_date is None:
            continue
        # Price rows do not name their receipt: take one equal observation for each line.
        price = session.scalar(select(ProductPriceHistory.id).where(
            ProductPriceHistory.family_id == family_id, ProductPriceHistory.product_id == line.product_id,
            ProductPriceHistory.supermarket_id.is_(None) if receipt.supermarket_id is None
            else ProductPriceHistory.supermarket_id == receipt.supermarket_id,
            ProductPriceHistory.date == receipt.purchase_date, ProductPriceHistory.unit_price == line.unit_price,
            ProductPriceHistory.unit == line.unit, ProductPriceHistory.id.not_in(removed)).limit(1))
        if receipt.status == "confirmed" and price is not None:
            removed.append(price)
    for statement in (
            delete(ProductPriceHistory).where(ProductPriceHistory.id.in_(removed)),
            delete(NormalizationReview).where(NormalizationReview.receipt_line_id.in_(lines)),
            delete(InventoryEntry).where(InventoryEntry.receipt_line_id.in_(lines)),
            delete(ReceiptEvent).where(ReceiptEvent.receipt_id == receipt.id),
            delete(ReceiptSubmission).where(ReceiptSubmission.receipt_id == receipt.id)):
        session.execute(statement)
    session.delete(receipt)
    session.flush()
    return True
