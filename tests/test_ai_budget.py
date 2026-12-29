"""Spending control for AI (706), used directly: no route or provider calls it yet."""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.application import ai_budget, ai_settings
from app.application.ai_budget import AIBusy, AIConfig, AILimitReached, AINotPermitted
from app.infrastructure.db.orm import AIBudget, AICall, Base, Family
from app.infrastructure.db.session import create_db_engine, create_session_factory

NOW = datetime(2026, 11, 30, 23, 50, tzinfo=timezone.utc)
SONNET = 'claude-sonnet-5-6'
# 10,000 input and 2,000 output tokens cost exactly 0.04 $ with Sonnet 5.6.
SIZE = dict(input_tokens=10_000, output_tokens=2_000)


@pytest.fixture
def db():
    engine = create_db_engine('sqlite://')
    Base.metadata.create_all(engine)
    sessions = create_session_factory(engine)
    with sessions.begin() as session:
        families = [Family(name='A'), Family(name='B')]
        session.add_all(families)
        session.flush()
        for family in families:
            ai_settings.change(session, family.id, True)
        ids = [family.id for family in families]
    yield sessions, ids
    engine.dispose()


def config(family=100_000, service=1_000_000, model=SONNET):
    return AIConfig(model=model, family_limit=family, service_limit=service)


def reserve(sessions, family, conf=None, now=NOW, **size):
    with sessions.begin() as session:
        return ai_budget.reserve(session, conf or config(), family, now=now, **(size or SIZE)).id


def finish(sessions, call, **tokens):
    with sessions.begin() as session:
        ai_budget.settle(session, call, **tokens)


def lose(sessions, call):
    with sessions.begin() as session:
        ai_budget.mark_unknown(session, call)


def spent(sessions, scope, month='2026-11'):
    with sessions() as session:
        return session.scalar(select(AIBudget.committed_micros).where(AIBudget.scope == str(scope), AIBudget.month == month)) or 0


def test_costs_are_integers_rounded_up():
    assert ai_budget.cost(SONNET, 10_000, 2_000) == 40_000
    assert ai_budget.cost('claude-haiku-5-5', 1, 1) == 1
    assert ai_budget.cost('claude-haiku-5-5', 10_000, 2_000) == 2_000
    for bad in ((-1, 0), (0, -1), (100_001, 0)):
        with pytest.raises(ValueError):
            ai_budget.cost('claude-haiku-5-5', *bad)
    with pytest.raises(ValueError):
        ai_budget.cost('claude-opus-5-6', 1, 1)


def test_default_limits_are_one_and_five_dollars():
    loaded = ai_budget.load_config({'PRODUCT_AI_ENABLED': '1'})
    assert loaded == AIConfig(model=SONNET, family_limit=1_000_000, service_limit=5_000_000)
    assert ai_budget.load_config({}) is None
    assert ai_budget.load_config({'PRODUCT_AI_ENABLED': '1', 'PRODUCT_AI_FAMILY_LIMIT_USD': '0.0000001'}) is None


def test_settling_returns_only_the_unused_part_once(db):
    sessions, (a, b) = db
    call = reserve(sessions, a)
    assert spent(sessions, a) == spent(sessions, 'service') == 40_000
    for _ in range(2):
        finish(sessions, call, input_tokens=5_000, output_tokens=1_000)
    assert spent(sessions, a) == spent(sessions, 'service') == 20_000 and spent(sessions, b) == 0
    with sessions() as session:
        row = session.get(AICall, call)
        assert (row.status, row.cost_micros, row.input_tokens, row.output_tokens) == ('settled', 20_000, 5_000, 1_000)


def test_cost_above_the_reserve_is_still_counted(db):
    sessions, (a, _) = db
    finish(sessions, reserve(sessions, a), input_tokens=10_000, output_tokens=20_000)
    assert spent(sessions, a) == 220_000
    with pytest.raises(AILimitReached):
        reserve(sessions, a)


def test_family_limit_is_exact_and_refusal_changes_nothing(db):
    sessions, (a, b) = db
    conf = config(family=80_000)
    for _ in range(2):
        lose(sessions, reserve(sessions, a, conf))
    with pytest.raises(AILimitReached) as error:
        reserve(sessions, a, conf)
    assert error.value.scope == 'family'
    assert spent(sessions, a) == spent(sessions, 'service') == 80_000
    with sessions() as session:
        assert len(session.scalars(select(AICall)).all()) == 2
    reserve(sessions, b, conf)


def test_service_limit_covers_every_family(db):
    sessions, (a, b) = db
    conf = config(service=79_999)
    reserve(sessions, a, conf)
    with pytest.raises(AILimitReached) as error:
        reserve(sessions, b, conf)
    assert error.value.scope == 'service' and spent(sessions, b) == 0


def test_one_call_at_a_time_and_lost_calls_keep_counting(db):
    sessions, (a, _) = db
    first = reserve(sessions, a)
    with pytest.raises(AIBusy):
        reserve(sessions, a, now=NOW + timedelta(minutes=9))
    reserve(sessions, a, now=NOW + timedelta(minutes=9, seconds=59) + timedelta(seconds=1))
    with sessions() as session:
        assert session.get(AICall, first).status == 'unknown'
    # The first reserve stays in November and the second belongs to December.
    assert spent(sessions, a) == 40_000 and spent(sessions, a, '2026-12') == 40_000


def test_late_result_corrects_the_month_it_was_reserved_in(db):
    sessions, (a, _) = db
    first = reserve(sessions, a)
    reserve(sessions, a, now=NOW + timedelta(minutes=20))
    finish(sessions, first, input_tokens=0, output_tokens=0)
    assert spent(sessions, a) == 0 and spent(sessions, a, '2026-12') == 40_000


def test_unknown_result_counts_in_full(db):
    sessions, (a, _) = db
    call = reserve(sessions, a)
    lose(sessions, call)
    assert spent(sessions, a) == 40_000
    finish(sessions, call, input_tokens=5_000, output_tokens=1_000)
    lose(sessions, call)
    assert spent(sessions, a) == 20_000


def test_permission_is_checked_when_reserving(db):
    sessions, (a, _) = db
    with sessions.begin() as session:
        ai_settings.change(session, a, False)
    for family, conf in ((a, config()), (uuid.uuid4(), config())):
        with pytest.raises(AINotPermitted):
            reserve(sessions, family, conf)
    with pytest.raises(AINotPermitted), sessions.begin() as session:
        ai_budget.reserve(session, None, a, now=NOW, **SIZE)
    assert spent(sessions, 'service') == 0


def test_calls_store_no_texts():
    assert set(AICall.__table__.columns.keys()) == {
        'id', 'family_id', 'month', 'model', 'status', 'started_at', 'reserved_micros', 'cost_micros',
        'input_tokens', 'output_tokens', 'created_at', 'updated_at'}
