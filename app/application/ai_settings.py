# @spectra US-013
# @spectra BR-017
"""Family permission to use AI. Accepting covers one version of the notice only."""
import uuid

from sqlalchemy import null, select, update
from sqlalchemy.orm import Session

from app.infrastructure.db.orm import AISettings, NormalizationReview, Receipt, ReceiptLine, insert_missing

# Raise it, together with the text in web/src/ai.tsx, whenever the provider or the data sent change.
NOTICE_VERSION = 1


def _accepted(row: AISettings | None) -> bool:
    return row is not None and row.enabled and row.notice_version == NOTICE_VERSION


def permitted(session: Session, family_id: uuid.UUID, *, lock: bool = False) -> bool:
    query = select(AISettings).where(AISettings.family_id == family_id)
    if lock:
        # Turning AI off waits for a reservation in progress, and the reverse.
        query = query.with_for_update().execution_options(populate_existing=True)
    return _accepted(session.scalars(query).first())


def change(session: Session, family_id: uuid.UUID, enabled: bool) -> None:
    insert_missing(session, AISettings, family_id=family_id, enabled=False, notice_version=NOTICE_VERSION)
    row = session.scalars(select(AISettings).where(AISettings.family_id == family_id)
                          .with_for_update().execution_options(populate_existing=True)).one()
    row.enabled, row.notice_version = enabled, NOTICE_VERSION
    if not enabled:
        own = (select(ReceiptLine.id).join(Receipt, Receipt.id == ReceiptLine.receipt_id)
               .where(Receipt.family_id == family_id))
        session.execute(update(NormalizationReview).where(
            NormalizationReview.receipt_line_id.in_(own), NormalizationReview.status == "pending")
            .values(ai_proposal=null()).execution_options(synchronize_session=False))
    session.flush()
