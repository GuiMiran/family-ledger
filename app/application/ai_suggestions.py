# @spectra US-016
# @spectra BR-021
# @spectra INV-011
# @spectra POL-005
"""Send what the family approved and store the proposals. The only code that calls an AI provider."""
import time
import uuid
from collections.abc import Collection

from sqlalchemy.orm import Session

from app.application import ai_budget, ai_preview, ai_settings
from app.application.product_reviews import owned_reviews
from app.domain.suggestions import InvalidAnswer, ProviderFailed, SuggestionProvider, decode, encode
from app.infrastructure.db.orm import NormalizationReview

PAUSE_SECONDS = 3_600


class NothingToSend(Exception):
    """The family removed every text."""


class TooMuchText(Exception):
    """The request would exceed the size that has a known price."""


class AIPaused(Exception):
    """A configuration error is waiting for the operator."""


class AIUnusable(Exception):
    """The call was made, or may have been, and gave no usable answer."""


def _unanswered(session: Session, family_id: uuid.UUID) -> dict[str, list[NormalizationReview]]:
    groups: dict[str, list[NormalizationReview]] = {}
    for review in session.scalars(owned_reviews(family_id).where(NormalizationReview.status == "pending")
                                  .order_by(NormalizationReview.id).with_for_update(of=NormalizationReview)
                                  .execution_options(populate_existing=True)):
        if not ai_preview.answered(review):
            groups.setdefault(ai_preview.text_key(review), []).append(review)
    return groups


class Suggester:
    def __init__(self, provider: SuggestionProvider):
        self.provider = provider
        # Kept in memory: a restart forgets it and may spend one more reservation.
        self.paused_until = float("-inf")

    def ask(self, session: Session, config: ai_budget.AIConfig | None, family_id: uuid.UUID, fingerprint: str, *,
            removed_items: Collection[uuid.UUID] = (), removed_products: Collection[uuid.UUID] = ()) -> dict:
        if time.monotonic() < self.paused_until:
            raise AIPaused()
        with session.begin():
            # Locked before looking, so that an equal second request sees what the first one did.
            if config is None or not ai_settings.permitted(session, family_id, lock=True):
                raise ai_budget.AINotPermitted()
            items = ai_preview.approve(session, family_id, fingerprint,
                                       removed_items=removed_items, removed_products=removed_products)
            if not items:
                raise NothingToSend()
            payload, codes = encode([(item.text, list(zip(item.product_ids, item.names))) for item in items])
            prepared = self.provider.prepare(config.model, payload)
            if prepared.input_tokens > ai_budget.MAX_INPUT_TOKENS:
                raise TooMuchText()
            call_id = ai_budget.reserve(session, config, family_id, input_tokens=prepared.input_tokens,
                                        output_tokens=prepared.output_tokens).id
            pending = _unanswered(session, family_id)
            for item in items:
                if item.text.lower() not in pending:  # Answered by hand a moment ago.
                    raise ai_preview.PreviewChanged()
                for review in pending[item.text.lower()]:
                    review.ai_proposal = {"attempts": ai_preview.attempts(review) + 1}

        reply = None
        try:
            reply = self.provider.send(prepared)
        except ProviderFailed as failed:
            if failed.pause:
                self.paused_until = time.monotonic() + PAUSE_SECONDS
        except Exception:  # noqa: BLE001 - whatever happened, the reserve stays and no text reaches a log
            pass
        results = None
        if reply is not None:
            try:
                results = decode(reply.answers, codes)
            except InvalidAnswer:
                pass

        with session.begin():
            # Same lock order as reserving: permission first.
            allowed = ai_settings.permitted(session, family_id, lock=True)
            if reply is None:
                ai_budget.mark_unknown(session, call_id)
            else:
                ai_budget.settle(session, call_id, input_tokens=reply.input_tokens, output_tokens=reply.output_tokens)
            if allowed and results is not None:
                pending = _unanswered(session, family_id)
                for item, result in zip(items, results):
                    for review in pending.get(item.text.lower(), ()):
                        review.ai_proposal = {**(review.ai_proposal or {}), **result}
        if not allowed:
            raise ai_budget.AINotPermitted()
        if results is None:
            raise AIUnusable()
        unknown = sum("unknown" in result for result in results)
        return {"proposed": len(results) - unknown, "unknown": unknown}
