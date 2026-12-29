# @spectra BR-018
# @spectra INV-009
"""Monthly AI spending limits, in integer millionths of a dollar.

The maximum cost is committed before any call and only drops when the provider
reports real use. Nothing here contacts a provider.
"""
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import ROUND_CEILING, Decimal, InvalidOperation

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.application import ai_settings
from app.infrastructure.db.orm import AIBudget, AICall, insert_missing

SERVICE = "service"
IN_FLIGHT_MINUTES = 10
DEFAULT_MODEL = "claude-sonnet-5-6"
# Dollars per million tokens, input and output, checked on 2026-12-29. Closed list: models that
# oblige the provider to keep content for 30 days are left out on purpose.
PRICES = {"claude-sonnet-5-6": (Decimal("2"), Decimal("10")), "claude-haiku-5-5": (Decimal("0.10"), Decimal("0.50"))}
# Above this size Haiku 5.5 has another price.
MAX_INPUT_TOKENS = 100_000


class AINotPermitted(Exception):
    """The operator or the family has not turned AI on."""


class AIBusy(Exception):
    """The family already has a call in progress."""


class AILimitReached(Exception):
    def __init__(self, scope: str):
        super().__init__(scope)
        self.scope = scope


@dataclass(frozen=True)
class AIConfig:
    model: str
    family_limit: int
    service_limit: int


def _micros(dollars: str) -> int:
    value = Decimal(dollars) * 1_000_000
    if not value.is_finite() or not 1 <= value <= 10**12:
        raise ValueError("Limit out of range")
    return int(value)


def load_config(env: Mapping[str, str]) -> AIConfig | None:
    """Return None, which means off, unless every operator value is valid."""
    if env.get("PRODUCT_AI_ENABLED") != "1":
        return None
    model = env.get("PRODUCT_AI_MODEL", DEFAULT_MODEL)
    try:
        limits = [_micros(env.get(f"PRODUCT_AI_{scope}_LIMIT_USD", default))
                  for scope, default in (("FAMILY", "1"), ("SERVICE", "5"))]
    except (InvalidOperation, ValueError):
        return None
    return AIConfig(model, *limits) if model in PRICES else None


def cost(model: str, input_tokens: int, output_tokens: int) -> int:
    if model not in PRICES or not 0 <= input_tokens <= MAX_INPUT_TOKENS or output_tokens < 0:
        raise ValueError("Unknown model or invalid token count")
    price_in, price_out = PRICES[model]
    return int((price_in * input_tokens + price_out * output_tokens).to_integral_value(ROUND_CEILING))


def _month(now: datetime) -> str:
    return now.astimezone(timezone.utc).strftime("%Y-%m")


def committed(session: Session, family_id: uuid.UUID, now: datetime | None = None) -> int:
    return session.scalar(select(AIBudget.committed_micros).where(
        AIBudget.scope == str(family_id), AIBudget.month == _month(now or datetime.now(timezone.utc)))) or 0


def reserve(session: Session, config: AIConfig | None, family_id: uuid.UUID, *, input_tokens: int,
            output_tokens: int, now: datetime | None = None) -> AICall:
    """Commit the maximum cost of one call. The caller must commit before calling the provider
    and roll back if this raises. Lock order: permission, call, service, family."""
    now = now or datetime.now(timezone.utc)
    if config is None or not ai_settings.permitted(session, family_id, lock=True):
        raise AINotPermitted()
    amount, month = cost(config.model, input_tokens, output_tokens), _month(now)
    # A call lost in a restart stops blocking the family, but its reserve keeps counting.
    session.execute(update(AICall).where(
        AICall.family_id == family_id, AICall.status == "in_flight",
        AICall.started_at <= now - timedelta(minutes=IN_FLIGHT_MINUTES)).values(status="unknown")
        .execution_options(synchronize_session=False))
    if session.scalar(select(AICall.id).where(AICall.family_id == family_id, AICall.status == "in_flight")):
        raise AIBusy()
    for scope, limit, name in ((SERVICE, config.service_limit, "service"), (str(family_id), config.family_limit, "family")):
        insert_missing(session, AIBudget, month=month, scope=scope, committed_micros=0)
        # Check and commit in one statement: concurrent calls cannot both see the same free amount.
        taken = session.execute(update(AIBudget).where(
            AIBudget.month == month, AIBudget.scope == scope, AIBudget.committed_micros + amount <= limit)
            .values(committed_micros=AIBudget.committed_micros + amount).execution_options(synchronize_session=False))
        if taken.rowcount != 1:
            raise AILimitReached(name)
    call = AICall(family_id=family_id, month=month, model=config.model, status="in_flight",
                  started_at=now, reserved_micros=amount)
    session.add(call)
    session.flush()
    return call


def _locked(session: Session, call_id: uuid.UUID) -> AICall:
    return session.scalars(select(AICall).where(AICall.id == call_id)
                           .with_for_update().execution_options(populate_existing=True)).one()


def settle(session: Session, call_id: uuid.UUID, *, input_tokens: int, output_tokens: int) -> None:
    """Replace the reserve with the real use, once, in the month that was reserved."""
    call = _locked(session, call_id)
    if call.status == "settled":
        return
    real = cost(call.model, input_tokens, output_tokens)
    for scope in (SERVICE, str(call.family_id)):
        session.execute(update(AIBudget).where(AIBudget.month == call.month, AIBudget.scope == scope)
                        .values(committed_micros=AIBudget.committed_micros + (real - call.reserved_micros))
                        .execution_options(synchronize_session=False))
    call.status, call.cost_micros = "settled", real
    call.input_tokens, call.output_tokens = input_tokens, output_tokens
    session.flush()


def mark_unknown(session: Session, call_id: uuid.UUID) -> None:
    """The call ended without reported use: free the family, keep the whole reserve."""
    call = _locked(session, call_id)
    if call.status == "in_flight":
        call.status = "unknown"
        session.flush()
