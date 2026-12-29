"""One-tap family access with synthetic people only."""
import hashlib
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.core.auth import issue_family_token
from app.infrastructure.db.migrations import initialize_database
from app.infrastructure.db.orm import AccessSession, Base, Family, FamilyMember
from app.infrastructure.db.session import create_db_engine
from app.main import create_app

CODE = 'synthetic-operator-invitation-1234567890'
SECRET = 'synthetic-test-jwt-secret-12345678901234567890'
APP = {'X-Family-Ledger': 'app'}
COOKIE = '__Host-family_session'


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def operator_link(monkeypatch, family_id, code=CODE):
    monkeypatch.setenv('FAMILY_INVITE_SHA256', digest(code))
    monkeypatch.setenv('FAMILY_INVITE_EXPIRES_AT', str(time.time() + 3600))
    monkeypatch.setenv('FAMILY_BOOTSTRAP_ID', str(family_id))


@pytest.fixture
def home(monkeypatch, tmp_path):
    family_id = uuid.uuid4()
    operator_link(monkeypatch, family_id)
    url = f'sqlite:///{tmp_path}/access.db'
    api = create_app(url, SECRET, initialize_schema=True)
    with api.state.sessions.begin() as session:
        session.add(Family(id=family_id, name='Synthetic home'))
    yield api, family_id, url
    api.state.engine.dispose()


def device(api):
    return TestClient(api, base_url='https://testserver', headers=APP)


def enter(api, code):
    client = device(api)
    response = client.post('/api/v1/access/exchange', json={'invitation': code})
    return client, response


def invite(admin, name='Persona sintética'):
    response = admin.post('/api/v1/access/members', json={'name': name})
    assert response.status_code == 201, response.text
    return response.json()['member']['id'], response.json()['invitation']


def inside(client):
    return client.get('/api/v1/receipts').status_code == 200


def test_personal_link_enters_and_survives_reload_without_token(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    _, code = invite(admin, '  Ana   sintética ')
    phone, answer = enter(api, code)
    assert answer.status_code == 200 and 'access_token' not in answer.json()
    assert answer.json()['member'] == {'name': 'Ana sintética', 'admin': False}
    cookie = answer.headers['set-cookie'].lower()
    for part in ('__host-family_session=', 'httponly', 'secure', 'samesite=strict', 'path=/', 'max-age=15552000'):
        assert part in cookie
    assert 'domain=' not in cookie and code not in answer.text + cookie
    # A reload only has the cookie.
    reloaded = device(api)
    reloaded.cookies.set(COOKIE, phone.cookies[COOKIE], domain='testserver.local')
    assert reloaded.get('/api/v1/access/session').json()['member']['name'] == 'Ana sintética'
    assert inside(reloaded)


def test_same_link_works_again_and_on_another_phone(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    _, code = invite(admin)
    phone, _ = enter(api, code)
    first = phone.cookies[COOKIE]
    assert phone.post('/api/v1/access/exchange', json={'invitation': code}).status_code == 200
    assert phone.cookies[COOKIE] == first
    tablet, _ = enter(api, code)
    assert inside(phone) and inside(tablet)
    person = admin.get('/api/v1/access/members').json()['members'][1]
    assert person['devices'] == 2 and person['last_seen_at']


def test_only_hashes_are_stored(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    _, code = invite(admin)
    phone, _ = enter(api, code)
    with api.state.sessions() as session:
        links = session.scalars(select(FamilyMember.link_sha256)).all()
        tokens = session.scalars(select(AccessSession.token_sha256)).all()
    assert digest(code) in links and digest(phone.cookies[COOKIE]) in tokens
    assert code not in links and phone.cookies[COOKIE] not in tokens
    assert code not in admin.get('/api/v1/access/members').text


def test_removing_one_person_is_immediate_and_leaves_the_rest(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    gone_id, gone_code = invite(admin, 'Uno')
    _, stays_code = invite(admin, 'Dos')
    gone, _ = enter(api, gone_code)
    stays, _ = enter(api, stays_code)
    assert admin.delete(f'/api/v1/access/members/{gone_id}').status_code == 204
    assert gone.get('/api/v1/receipts').status_code == 401
    assert enter(api, gone_code)[1].status_code == 401
    assert inside(stays) and inside(admin)
    assert admin.delete(f'/api/v1/access/members/{gone_id}').status_code == 404


def test_new_link_replaces_the_old_one_and_its_sessions(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    person, old = invite(admin)
    phone, _ = enter(api, old)
    new = admin.post(f'/api/v1/access/members/{person}/link').json()['invitation']
    assert new != old and phone.get('/api/v1/receipts').status_code == 401
    assert enter(api, old)[1].status_code == 401
    assert inside(enter(api, new)[0])


def test_unopened_link_expires_but_an_opened_one_does_not(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    _, unopened = invite(admin, 'Uno')
    opened_id, opened = invite(admin, 'Dos')
    enter(api, opened)
    past = datetime.now(timezone.utc) - timedelta(days=1)
    with api.state.sessions.begin() as session:
        assert session.get(FamilyMember, uuid.UUID(opened_id)).link_expires_at is None
        session.execute(update(FamilyMember).where(FamilyMember.link_sha256 == digest(unopened))
                        .values(link_expires_at=past))
    refused = enter(api, unopened)[1]
    unknown = enter(api, 'z' * 43)[1]
    assert refused.status_code == unknown.status_code == 401 and refused.json() == unknown.json()
    assert enter(api, opened)[1].status_code == 200


def test_session_expires_after_disuse_and_renews_with_use(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    _, code = invite(admin)
    phone, _ = enter(api, code)
    mine = AccessSession.token_sha256 == digest(phone.cookies[COOKIE])
    soon = datetime.now(timezone.utc) + timedelta(days=1)
    with api.state.sessions.begin() as session:
        session.execute(update(AccessSession).where(mine).values(expires_at=soon))
    renewed = phone.get('/api/v1/access/session')
    assert renewed.status_code == 200 and 'max-age=15552000' in renewed.headers['set-cookie'].lower()
    with api.state.sessions.begin() as session:
        assert session.scalar(select(AccessSession.expires_at).where(mine)).replace(tzinfo=timezone.utc) > soon
        session.execute(update(AccessSession).where(mine).values(expires_at=soon - timedelta(days=2)))
    assert phone.get('/api/v1/access/session').status_code == 401
    assert phone.get('/api/v1/receipts').status_code == 401


def test_only_the_admin_session_manages_people(home):
    api, family_id, _ = home
    admin, _ = enter(api, CODE)
    person, code = invite(admin)
    phone, _ = enter(api, code)
    bearer = device(api)
    bearer.headers['Authorization'] = 'Bearer ' + issue_family_token(SECRET, family_id)
    assert inside(bearer)
    for client, status in ((phone, 403), (bearer, 403), (device(api), 401)):
        assert client.get('/api/v1/access/members').status_code == status
        assert client.post('/api/v1/access/members', json={'name': 'X'}).status_code == status
        assert client.post(f'/api/v1/access/members/{person}/link').status_code == status
        assert client.delete(f'/api/v1/access/members/{person}').status_code == status
    assert inside(phone)


def test_admin_cannot_lock_themselves_out(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    me = admin.get('/api/v1/access/members').json()['members'][0]
    assert me['admin'] is True
    assert admin.delete(f"/api/v1/access/members/{me['id']}").status_code == 409
    assert admin.post(f"/api/v1/access/members/{me['id']}/link").status_code == 409
    assert inside(admin)


def test_families_stay_apart(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    other = uuid.uuid4()
    with api.state.sessions.begin() as session:
        session.add(Family(id=other, name='Other synthetic home'))
        session.flush()
        stranger = FamilyMember(family_id=other, name='Ajena', role='member', link_sha256=digest('y' * 43))
        session.add(stranger)
        session.flush()
        stranger_id = stranger.id
    assert 'Ajena' not in admin.get('/api/v1/access/members').text
    assert admin.delete(f'/api/v1/access/members/{stranger_id}').status_code == 404
    assert admin.post(f'/api/v1/access/members/{stranger_id}/link').status_code == 404
    visitor, answer = enter(api, 'y' * 43)
    assert answer.status_code == 200
    assert visitor.get('/api/v1/shopping/profile').json()['family_name'] == 'Other synthetic home'
    assert admin.get('/api/v1/shopping/profile').json()['family_name'] == 'Synthetic home'
    # The client never chooses the family.
    assert admin.post('/api/v1/access/members', json={'name': 'X', 'family_id': str(other)}).status_code == 422


def test_cookie_changes_need_the_app_header(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    person, code = invite(admin)
    forged = TestClient(api, base_url='https://testserver')
    forged.cookies.set(COOKIE, admin.cookies[COOKIE], domain='testserver.local')
    assert forged.get('/api/v1/receipts').status_code == 200
    assert forged.post('/api/v1/access/members', json={'name': 'X'}).status_code == 403
    assert forged.delete(f'/api/v1/access/members/{person}').status_code == 403
    assert forged.post('/api/v1/access/logout').status_code == 403
    assert forged.put('/api/v1/shopping/profile', json={}).status_code == 403
    assert enter(api, code)[1].status_code == 200


def test_bearer_wins_over_cookie(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    assert admin.get('/api/v1/receipts', headers={'Authorization': 'Bearer invalid'}).status_code == 401


def test_logout_closes_only_this_device(home):
    api, _, _ = home
    admin, _ = enter(api, CODE)
    _, code = invite(admin)
    phone, _ = enter(api, code)
    tablet, _ = enter(api, code)
    stolen = phone.cookies[COOKIE]
    answer = phone.post('/api/v1/access/logout')
    assert answer.status_code == 204 and 'max-age=0' in answer.headers['set-cookie'].lower()
    copy = device(api)
    copy.cookies.set(COOKIE, stolen, domain='testserver.local')
    assert copy.get('/api/v1/receipts').status_code == 401
    assert inside(tablet) and enter(api, code)[1].status_code == 200


def test_changing_the_operator_link_closes_its_sessions_only(home, monkeypatch):
    api, family_id, url = home
    admin, answer = enter(api, CODE)
    assert answer.json()['member']['admin'] is True and answer.json()['access_token']
    _, code = invite(admin)
    phone, _ = enter(api, code)
    operator_link(monkeypatch, family_id, 'another-synthetic-operator-code-1234567890')
    restarted = create_app(url, SECRET)
    for client, status in ((admin, 401), (phone, 200)):
        again = device(restarted)
        again.cookies.set(COOKIE, client.cookies[COOKIE], domain='testserver.local')
        assert again.get('/api/v1/receipts').status_code == status
    assert enter(restarted, CODE)[1].status_code == 401
    fresh, _ = enter(restarted, 'another-synthetic-operator-code-1234567890')
    names = [person['name'] for person in fresh.get('/api/v1/access/members').json()['members']]
    assert names == ['Administración', 'Persona sintética']
    restarted.state.engine.dispose()


def test_personal_links_work_without_operator_configuration(home, monkeypatch):
    api, _, url = home
    admin, _ = enter(api, CODE)
    _, code = invite(admin)
    monkeypatch.delenv('FAMILY_INVITE_SHA256')
    restarted = create_app(url, SECRET)
    assert inside(enter(restarted, code)[0])
    restarted.state.engine.dispose()


@pytest.mark.parametrize('name', ['', '   ', 'x' * 61, 'mal\nnombre'])
def test_invalid_names_are_rejected(home, name):
    admin, _ = enter(home[0], CODE)
    assert admin.post('/api/v1/access/members', json={'name': name}).status_code == 422


def test_number_of_people_is_bounded(home):
    admin, _ = enter(home[0], CODE)
    for number in range(20):
        invite(admin, f'Persona {number}')
    assert admin.post('/api/v1/access/members', json={'name': 'Otra'}).status_code == 409


def test_existing_database_gains_the_tables_and_keeps_its_data(tmp_path):
    engine = create_db_engine(f'sqlite:///{tmp_path}/old.db')
    new = {'family_members', 'access_sessions'}
    old = [table for name, table in Base.metadata.tables.items() if name not in new]
    Base.metadata.create_all(engine, tables=old)
    with engine.begin() as connection:
        connection.execute(Family.__table__.insert().values(id=uuid.uuid4(), name='Kept', members_count=1))
    assert initialize_database(engine) == {'status': 'current'}
    with engine.connect() as connection:
        assert connection.scalar(select(Family.name)) == 'Kept'
        assert connection.execute(select(FamilyMember.id)).all() == []
    engine.dispose()
