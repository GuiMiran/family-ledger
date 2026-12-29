# @spectra US-011
# @spectra BR-015
"""Household answers for receipt lines that normalization could not recognize."""
import unicodedata
import uuid

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.application.receipt_ingestion import IngestionResult, ReceiptIngestionService
from app.domain.normalization.pipeline import MatchResult
from app.infrastructure.db.orm import (
    Family, InventoryEntry, NormalizationReview, Product, ProductAlias, Receipt,
    ReceiptLine, Supermarket,
)


class ReviewNotFound(LookupError):
    """Missing and foreign rows are deliberately indistinguishable."""


class ReviewConflict(ValueError):
    pass


def clean_name(value: str) -> str:
    return " ".join(value.split())


def _name_key(value: str) -> str:
    return clean_name(unicodedata.normalize("NFC", value)).casefold()


def _search_key(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return clean_name("".join(c for c in decomposed if not unicodedata.combining(c))).casefold()


def product_view(product: Product) -> dict:
    return {"id": str(product.id), "name": product.canonical_name, "unit": product.default_unit}


def _text_key(value: str) -> str:
    # Same equality as ExactMatcher: printed text without case.
    return value.lower().strip()


def visible_products(family_id):
    return (select(Product).where(or_(Product.family_id.is_(None), Product.family_id == family_id))
            .order_by(Product.canonical_name, Product.id))


def search_products(session: Session, family_id: uuid.UUID, query: str, limit: int) -> list[dict]:
    words = _search_key(query).split()
    found = []
    for product in session.scalars(visible_products(family_id)):
        name = _search_key(product.canonical_name)
        if all(word in name for word in words):
            found.append(product_view(product))
            if len(found) == limit:
                break
    return found


def owned_reviews(family_id):
    # Lines of a pending receipt are replaced on confirmation, so they are not offered.
    return (select(NormalizationReview, ReceiptLine, Receipt)
            .join(ReceiptLine, ReceiptLine.id == NormalizationReview.receipt_line_id)
            .join(Receipt, Receipt.id == ReceiptLine.receipt_id)
            .where(Receipt.family_id == family_id, Receipt.status == "confirmed"))


def _proposal(review: NormalizationReview, visible: dict[str, Product]) -> dict | None:
    """What the AI answered. It is only shown: confirming goes through resolve_review."""
    stored = review.ai_proposal or {}
    if "new_name" in stored:
        return {"kind": "new", "name": stored["new_name"]}
    if stored.get("product_id") in visible:
        return {"kind": "product", "product": product_view(visible[stored["product_id"]])}
    return {"kind": "unknown"} if set(stored) - {"attempts"} else None


def list_reviews(session: Session, family_id: uuid.UUID, limit: int, offset: int) -> dict:
    groups: dict[tuple, dict] = {}
    rows = session.execute(
        owned_reviews(family_id).add_columns(Supermarket.name)
        .outerjoin(Supermarket, Supermarket.id == NormalizationReview.supermarket_id)
        .where(NormalizationReview.status == "pending")
        .order_by(NormalizationReview.created_at, NormalizationReview.id))
    visible = {str(p.id): p for p in session.scalars(visible_products(family_id))}
    for review, line, receipt, store in rows:
        group = groups.setdefault((_text_key(review.alias_text), review.supermarket_id), {
            "id": str(review.id), "text": review.alias_text, "store": store, "unit": line.unit,
            "occurrences": 0, "last_purchase": None, "proposal": None})
        group["proposal"] = group["proposal"] or _proposal(review, visible)
        group["occurrences"] += 1
        if receipt.purchase_date and (group["last_purchase"] is None or receipt.purchase_date > group["last_purchase"]):
            group["last_purchase"] = receipt.purchase_date
    items = list(groups.values())
    return {"total": len(items), "items": items[offset:offset + limit]}


def _existing_name(session, family_id, name):
    key = _name_key(name)
    return next((p for p in session.scalars(visible_products(family_id)) if _name_key(p.canonical_name) == key), None)


def apply_manual_match(session: Session, line: ReceiptLine, supermarket_id, product_id, family_id) -> None:
    learned = [alias for alias in session.scalars(select(ProductAlias).where(
        ProductAlias.family_id == family_id, ProductAlias.supermarket_id == supermarket_id
    ).order_by(ProductAlias.id)) if _text_key(alias.alias_text) == _text_key(line.description)]
    # An explicit answer supersedes an earlier guess for the same printed text.
    for index, alias in enumerate(learned):
        if index:
            session.delete(alias)
        else:
            alias.product_id, alias.match_type, alias.confidence = product_id, "manual", 1
            alias.alias_text = line.description
    session.flush()
    ReceiptIngestionService(session)._apply_match(
        line, MatchResult(product_id=product_id, match_type="manual", confidence=1.0),
        supermarket_id, family_id, IngestionResult(receipt_id=line.receipt_id), learn=True)
    session.execute(update(InventoryEntry).where(
        InventoryEntry.receipt_line_id == line.id, InventoryEntry.family_id == family_id
    ).values(product_id=product_id))


def resolve_review(session: Session, family_id: uuid.UUID, review_id: uuid.UUID, *,
                   product_id: uuid.UUID | None = None, new_name: str | None = None,
                   new_unit: str = "unit") -> dict:
    """Resolve one doubt and its pending repetitions inside the caller's transaction."""
    # Serialize answers of one household; receipt inserts may still reference the row.
    session.execute(select(Family.id).where(Family.id == family_id).with_for_update(key_share=True))
    found = session.execute(owned_reviews(family_id).where(NormalizationReview.id == review_id)).first()
    if found is None:
        raise ReviewNotFound()
    review, line, _ = found
    if product_id is not None:
        product = session.scalars(visible_products(family_id).where(Product.id == product_id)).first()
        if product is None:
            raise ReviewNotFound()
    else:
        product = None

    if review.status != "pending":
        current = session.get(Product, line.product_id) if line.product_id else None
        same = current is not None and (
            current.id == product.id if product is not None else _name_key(current.canonical_name) == _name_key(new_name))
        if not same:
            raise ReviewConflict()
        return {"product": product_view(current), "resolved": 0}

    if product is None:
        product = _existing_name(session, family_id, new_name)
    if product is None:
        product = Product(family_id=family_id, canonical_name=clean_name(new_name), default_unit=new_unit)
        session.add(product)
        session.flush()
    repeated = [row for row in session.execute(owned_reviews(family_id).where(
        NormalizationReview.status == "pending", NormalizationReview.supermarket_id == review.supermarket_id
    ).order_by(NormalizationReview.id)) if _text_key(row[0].alias_text) == _text_key(review.alias_text)]
    for pending, pending_line, _ in repeated:
        apply_manual_match(session, pending_line, pending.supermarket_id, product.id, family_id)
        pending.status = "resolved"
        session.flush()
    return {"product": product_view(product), "resolved": len(repeated)}
