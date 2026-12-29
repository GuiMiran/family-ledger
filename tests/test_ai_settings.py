"""Family permission for AI (706). SQLite and synthetic data only; no provider exists."""
import hashlib
import time
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.application import ai_settings
from app.core.auth import issue_family_token
from app.infrastructure.db.migrations import initialize_database
from app.infrastructure.db.orm import (
    AISettings, Base, Family, NormalizationReview, Receipt, ReceiptLine,
)
from app.infrastructure.db.session import create_db_engine
from app.main import create_app

CODE = 'synthetic-operator-invitation-1234567890'
SECRET = 'synthetic-test-jwt-secret-12345678901234567890'
PATH = '/api/v1/ai/settings'
ON = {'enabled': True, 'notice_version': ai_settings.NOTICE_VERSION}


@pytest.fixture
def make(monkeypatch, tmp_path):
    apps = []
    family_id = uuid.uuid4()
    for name in ('PRODUCT_AI_ENABLED', 'PRODUCT_AI_MODEL', 'PRODUCT_AI_FAMILY_LIMIT_USD', 'PRODUCT_AI_SERVICE_LIMIT_USD'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('FAMILY_INVITE_SHA256', hashlib.sha256(CODE.encode()).hexdigest())
    monkeypatch.setenv('FAMILY_INVITE_EXPIRES_AT', str(time.time() + 3600))
    monkeypatch.setenv('FAMILY_BOOTSTRAP_ID', str(family_id))

    def build(provider=object(), enabled='1', **env):
        monkeypatch.setenv('PRODUCT_AI_ENABLED', enabled)
        for name, value in env.items():
            monkeypatch.setenv(name, value)
        api = create_app(f'sqlite:///{tmp_path}/ai.db', SECRET, initialize_schema=True, ai_provider=provider)
        with api.state.sessions.begin() as session:
            if session.get(Family, family_id) is None:
                session.add(Family(id=family_id, name='Synthetic home'))
        apps.append(api)
        return api, family_id
    yield build
    for api in apps:
        api.state.engine.dispose()


def enter(api, code=CODE):
    client = TestClient(api, base_url='https://testserver', headers={'X-Family-Ledger': 'app'})
    assert client.post('/api/v1/access/exchange', json={'invitation': code}).status_code == 200
    return client


def person(api, admin):
    return enter(api, admin.post('/api/v1/access/members', json={'name': 'Persona'}).json()['invitation'])


@pytest.mark.parametrize('provider,enabled', [(None, '1'), (object(), ''), (object(), '0'), (object(), 'yes please')])
def test_unavailable_until_provider_and_operator_agree(make, provider, enabled):
    api, _ = make(provider, enabled)
    admin = enter(api)
    assert admin.get(PATH).json() == {
        'available': False, 'enabled': False, 'can_enable': False,
        'notice_version': ai_settings.NOTICE_VERSION, 'used_usd': '0.00', 'limit_usd': None}
    assert admin.put(PATH, json=ON).status_code == 409
    assert admin.put(PATH, json={'enabled': False}).status_code == 200


def test_published_app_has_no_provider(monkeypatch):
    monkeypatch.setenv('PRODUCT_AI_ENABLED', '1')
    api = create_app('sqlite://', SECRET, initialize_schema=True)
    assert api.state.ai_config is None
    api.state.engine.dispose()


@pytest.mark.parametrize('name,value', [
    ('PRODUCT_AI_FAMILY_LIMIT_USD', '0'), ('PRODUCT_AI_FAMILY_LIMIT_USD', '-1'), ('PRODUCT_AI_FAMILY_LIMIT_USD', ''),
    ('PRODUCT_AI_SERVICE_LIMIT_USD', 'nan'), ('PRODUCT_AI_SERVICE_LIMIT_USD', 'inf'), ('PRODUCT_AI_SERVICE_LIMIT_USD', 'five'),
    ('PRODUCT_AI_MODEL', 'claude-opus-5-6'), ('PRODUCT_AI_MODEL', '')])
def test_invalid_configuration_turns_ai_off(make, name, value):
    api, _ = make(**{name: value})
    assert enter(api).get(PATH).json()['available'] is False


def test_only_administration_turns_on_and_anyone_turns_off(make):
    api, family_id = make()
    admin = enter(api)
    member = person(api, admin)
    bearer = TestClient(api, headers={'Authorization': 'Bearer ' + issue_family_token(SECRET, family_id)})
    start = admin.get(PATH).json()
    assert (start['available'], start['enabled'], start['can_enable'], start['limit_usd']) == (True, False, True, '1.00')
    for other in (member, bearer):
        assert other.get(PATH).json()['can_enable'] is False
        assert other.put(PATH, json=ON).status_code == 403
    assert admin.get(PATH).json()['enabled'] is False
    assert admin.put(PATH, json=ON).json()['enabled'] is True
    assert member.get(PATH).json()['enabled'] is True
    assert member.put(PATH, json={'enabled': False}).json()['enabled'] is False
    assert admin.get(PATH).json()['enabled'] is False


@pytest.mark.parametrize('body,status', [
    ({'enabled': True}, 409), ({'enabled': True, 'notice_version': ai_settings.NOTICE_VERSION + 1}, 409),
    ({}, 422), ({'enabled': 'true'}, 422), ({**ON, 'family_id': 'x'}, 422)])
def test_turning_on_needs_the_current_notice(make, body, status):
    api, _ = make()
    admin = enter(api)
    assert admin.put(PATH, json=body).status_code == status
    assert admin.get(PATH).json()['enabled'] is False


def test_new_notice_ends_the_previous_permission(make, monkeypatch):
    api, family_id = make()
    admin = enter(api)
    admin.put(PATH, json=ON)
    monkeypatch.setattr(ai_settings, 'NOTICE_VERSION', ai_settings.NOTICE_VERSION + 1)
    assert admin.get(PATH).json()['enabled'] is False
    with api.state.sessions() as session:
        assert ai_settings.permitted(session, family_id) is False


def test_access_is_required_and_other_website_cannot_change_it(make):
    api, _ = make()
    assert TestClient(api).get(PATH).status_code == 401
    admin = enter(api)
    del admin.headers['X-Family-Ledger']
    assert admin.put(PATH, json=ON).status_code == 403
    stranger = TestClient(api, headers={'Authorization': 'Bearer ' + issue_family_token(SECRET, uuid.uuid4())})
    assert stranger.get(PATH).status_code == 403
    assert stranger.put(PATH, json={'enabled': False}).status_code == 403


def test_turning_off_deletes_only_own_unconfirmed_proposals(make):
    api, family_id = make()
    admin = enter(api)
    admin.put(PATH, json=ON)
    with api.state.sessions.begin() as session:
        other = Family(name='Other')
        session.add(other)
        session.flush()
        for owner, status in ((family_id, 'pending'), (family_id, 'resolved'), (other.id, 'pending')):
            receipt = Receipt(family_id=owner, status='confirmed', total_amount=1)
            session.add(receipt)
            session.flush()
            line = ReceiptLine(receipt_id=receipt.id, line_number=1, raw_text='X', description='X',
                               quantity=1, unit='unit', line_total=1)
            session.add(line)
            session.flush()
            session.add(NormalizationReview(receipt_line_id=line.id, alias_text='X', status=status, ai_proposal={'synthetic': 1}))
    assert admin.put(PATH, json={'enabled': False}).status_code == 200
    with api.state.sessions() as session:
        kept = session.execute(select(Receipt.family_id, NormalizationReview.status, NormalizationReview.ai_proposal)
            .join(ReceiptLine, ReceiptLine.receipt_id == Receipt.id)
            .join(NormalizationReview, NormalizationReview.receipt_line_id == ReceiptLine.id)).all()
    assert {(family == family_id, status): proposal for family, status, proposal in kept} == {
        (True, 'pending'): None, (True, 'resolved'): {'synthetic': 1}, (False, 'pending'): {'synthetic': 1}}


def test_existing_database_gains_the_tables_and_keeps_its_data(tmp_path):
    engine = create_db_engine(f'sqlite:///{tmp_path}/old.db')
    new = {'ai_settings', 'ai_budgets', 'ai_calls'}
    Base.metadata.create_all(engine, tables=[t for n, t in Base.metadata.tables.items() if n not in new])
    with engine.begin() as connection:
        connection.execute(Family.__table__.insert().values(id=uuid.uuid4(), name='Kept', members_count=1))
    assert initialize_database(engine) == {'status': 'current'}
    with engine.connect() as connection:
        assert connection.scalar(select(Family.name)) == 'Kept'
        assert connection.execute(select(AISettings.family_id)).all() == []
    engine.dispose()


def test_screen_shows_the_same_notice_version_as_the_server():
    source = (Path(__file__).parents[1] / 'web/src/ai.tsx').read_text()
    assert f'const NOTICE={ai_settings.NOTICE_VERSION};' in source
