# @spectra US-014
# @spectra BR-019
# @spectra INV-010
"""What would leave for the AI, shown to the family first. Nothing here sends, stores or logs it."""
import hashlib
import json
import uuid
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.application.product_reviews import owned_reviews, visible_products
from app.domain.ai_privacy import clean, exclusion
from app.infrastructure.db.orm import NormalizationReview, ProductAlias
from app.infrastructure.normalization.matchers import normalize_text

MAX_ITEMS = 40
MAX_CANDIDATES = 8
# Low on purpose: AI is needed when texts look little alike, and MAX_CANDIDATES bounds what leaves.
MIN_LIKENESS = 0.25


class PreviewChanged(Exception):
    """What the family saw is no longer what would leave. Show it again."""


@dataclass(frozen=True)
class ApprovedItem:
    review_id: uuid.UUID
    text: str
    names: tuple[str, ...]


def _trigrams(text: str) -> frozenset[str]:
    return frozenset(f"  {word} "[i:i + 3] for word in normalize_text(text).split() for i in range(len(word) + 1))


def _likeness(one: frozenset, other: frozenset) -> float:
    return 2 * len(one & other) / (len(one) + len(other)) if one and other else 0.0


def _candidates(session: Session, family_id: uuid.UUID):
    """Names that may leave, and every wording that finds them whatever the store."""
    names = {p.id: clean(p.canonical_name) for p in session.scalars(visible_products(family_id))}
    names = {key: name for key, name in names.items() if name and exclusion(name) is None}
    wordings = {key: {_trigrams(name)} for key, name in names.items()}
    for product_id, alias in session.execute(select(ProductAlias.product_id, ProductAlias.alias_text).where(
            or_(ProductAlias.family_id.is_(None), ProductAlias.family_id == family_id))):
        if product_id in wordings:
            wordings[product_id].add(_trigrams(alias))
    return names, wordings


def build(session: Session, family_id: uuid.UUID) -> dict:
    groups: dict[str, tuple[uuid.UUID, str]] = {}
    for review, _, _ in session.execute(owned_reviews(family_id).where(NormalizationReview.status == "pending")
                                        .order_by(NormalizationReview.created_at, NormalizationReview.id)):
        # The store never leaves, so the same text in two stores is one question.
        text = clean(review.alias_text)
        if text and review.ai_proposal is None:
            groups.setdefault(text.lower(), (review.id, text))
    checked = [(review_id, text, exclusion(text)) for review_id, text in groups.values()]
    allowed = [(review_id, text) for review_id, text, reason in checked if reason is None]

    names, wordings = _candidates(session, family_id)
    items, used = [], {}
    for review_id, text in allowed[:MAX_ITEMS]:
        wanted = _trigrams(text)
        scored = ((max(_likeness(wanted, wording) for wording in wordings[key]), key) for key in names)
        best = sorted((-score, names[key], str(key)) for score, key in scored if score >= MIN_LIKENESS)[:MAX_CANDIDATES]
        used.update({key: name for _, name, key in best})
        items.append({"id": str(review_id), "text": text, "product_ids": [key for _, _, key in best]})
    products = [{"id": key, "name": name} for key, name in used.items()]
    content = json.dumps([items, products], ensure_ascii=False, separators=(",", ":"))
    return {"items": items, "products": products,
            "excluded": [{"text": text, "reason": reason} for _, text, reason in checked if reason],
            "waiting": max(0, len(allowed) - MAX_ITEMS),
            "fingerprint": hashlib.sha256(content.encode()).hexdigest()}


def approve(session: Session, family_id: uuid.UUID, fingerprint: str, *,
            removed_items: Collection[uuid.UUID] = (), removed_products: Collection[uuid.UUID] = ()) -> list[ApprovedItem]:
    """Return exactly what the family saw minus what it removed, or raise PreviewChanged.

    No route calls this yet: sending also needs a reservation from ai_budget.reserve."""
    shown = build(session, family_id)
    names = {uuid.UUID(p["id"]): p["name"] for p in shown["products"]}
    items = {uuid.UUID(i["id"]): i for i in shown["items"]}
    if shown["fingerprint"] != fingerprint or set(removed_items) - set(items) or set(removed_products) - set(names):
        raise PreviewChanged()
    return [ApprovedItem(key, item["text"], tuple(
                names[product] for product in map(uuid.UUID, item["product_ids"]) if product not in removed_products))
            for key, item in items.items() if key not in removed_items]
