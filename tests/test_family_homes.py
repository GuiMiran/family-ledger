"""Separate homes created by the operator. Synthetic people only."""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, update

from app.core.auth import issue_family_token
from app.infrastructure.db.migrations import initialize_database
from app.infrastructure.db.orm import Base, Family, FamilyHome, FamilyMember
from app.infrastructure.db.session import create_db_engine
from tests.test_family_access import CODE, SECRET, device, digest, enter, home, inside, invite  # noqa: F401

HOMES = '/api/v1/access/homes'


def create(admin, name='Casa sintética B', owner='Hermano sintético'):
    response = admin.post(HOMES, json={'name': name, 'owner': owner})
    assert response.status_code == 201, response.text
    return response.json()['home'], response.json()['invitation']


def receipt(text):
    return {'supermarket_key': 'generic', 'purchase_date': '2026-11-07', 'total_amount': '4.00', 'total_vat': '0.00',
            'pending_fields': [], 'lines': [{'line_number': 1, 'raw_text': text, 'description': text, 'quantity': '1',
                                             'unit': 'unit', 'line_total': '4.00', 'unit_price': '4.00'}]}


def buy(client, text):
    answer = client.post('/api/v1/receipts', json=receipt(text), headers={'Idempotency-Key': text})
    assert answer.status_code == 201, answer.text
    return answer.json()['id']


def test_new_home_starts_empty_and_data_never_crosses(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    mine = buy(admin, 'MINE')
    row, code = create(admin, '  Casa de   prueba ', 'Hermano')
    assert row['name'] == 'Casa de prueba' and row['owner'] == 'Hermano' and row['last_seen_at'] is None
    brother, answer = enter(api, code)
    assert answer.json()['member'] == {'name': 'Hermano', 'admin': True, 'operator': False}
    assert brother.get('/api/v1/receipts').json() == [] and brother.get('/api/v1/inventory').json()['items'] == []
    assert brother.get('/api/v1/shopping/profile').json()['family_name'] == 'Casa de prueba'
    assert brother.get(f'/api/v1/receipts/{mine}').status_code == 404
    theirs = buy(brother, 'THEIRS')
    assert admin.get(f'/api/v1/receipts/{theirs}').status_code == 404
    assert [r['id'] for r in admin.get('/api/v1/receipts').json()] == [mine]


def test_owner_invites_only_into_their_home(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    my_person, _ = invite(admin, 'De mi casa')
    _, code = create(admin)
    brother, _ = enter(api, code)
    person, link = invite(brother, 'Cuñada sintética')
    partner, answer = enter(api, link)
    assert answer.json()['member'] == {'name': 'Cuñada sintética', 'admin': False, 'operator': False}
    buy(brother, 'SHARED AT HOME')
    assert len(partner.get('/api/v1/receipts').json()) == 1
    people = brother.get('/api/v1/access/members').json()['members']
    assert [(p['name'], p['admin']) for p in people] == [('Hermano sintético', True), ('Cuñada sintética', False)]
    assert 'Cuñada' not in admin.get('/api/v1/access/members').text
    for client, target in ((brother, my_person), (admin, person)):
        assert client.delete(f'/api/v1/access/members/{target}').status_code == 404
        assert client.post(f'/api/v1/access/members/{target}/link').status_code == 404
    assert partner.get('/api/v1/access/members').status_code == 403
    # Owners cannot lock themselves out.
    assert brother.delete(f"/api/v1/access/members/{people[0]['id']}").status_code == 409
    assert brother.post(f"/api/v1/access/members/{people[0]['id']}/link").status_code == 409


def test_only_the_operator_manages_homes(home):  # noqa: F811
    api, family_id, _ = home
    admin, _ = enter(api, CODE)
    row, code = create(admin)
    _, link = invite(admin)
    bearer = device(api)
    bearer.headers['Authorization'] = 'Bearer ' + issue_family_token(SECRET, family_id)
    for client, status in ((enter(api, code)[0], 403), (enter(api, link)[0], 403), (bearer, 403), (device(api), 401)):
        assert client.get(HOMES).status_code == status
        assert client.post(HOMES, json={'name': 'X', 'owner': 'Y'}).status_code == status
        assert client.post(f"{HOMES}/{row['id']}/link").status_code == status
        assert client.delete(f"{HOMES}/{row['id']}").status_code == status
    # The operator's own family and unknown ids are not homes.
    for unknown in (family_id, uuid.uuid4()):
        assert admin.delete(f'{HOMES}/{unknown}').status_code == 404
        assert admin.post(f'{HOMES}/{unknown}/link').status_code == 404


def test_list_shows_no_private_data(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    _, code = create(admin)
    brother, _ = enter(api, code)
    invite(brother, 'Persona privada')
    buy(brother, 'PRIVATE PURCHASE')
    answer = admin.get(HOMES)
    assert set(answer.json()['homes'][0]) == {'id', 'name', 'owner', 'devices', 'last_seen_at', 'has_access'}
    assert answer.json()['homes'][0]['devices'] == 1 and answer.json()['homes'][0]['has_access'] is True
    assert 'Persona privada' not in answer.text and 'PRIVATE' not in answer.text and code not in answer.text


def test_closing_a_home_stops_everyone_there_and_keeps_its_data(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    row, code = create(admin)
    _, other_code = create(admin, 'Casa sintética C', 'Hermana sintética')
    brother, _ = enter(api, code)
    _, link = invite(brother)
    _, unopened = invite(brother, 'Sin abrir')
    partner, _ = enter(api, link)
    sister, _ = enter(api, other_code)
    kept = buy(brother, 'KEPT')
    assert admin.delete(f"{HOMES}/{row['id']}").status_code == 204
    assert not inside(brother) and not inside(partner) and inside(sister) and inside(admin)
    for value in (code, link, unopened):
        assert enter(api, value)[1].status_code == 401
    closed = admin.get(HOMES).json()['homes'][0]
    assert closed['id'] == row['id'] and closed['has_access'] is False and closed['devices'] == 0
    again = admin.post(f"{HOMES}/{row['id']}/link").json()
    assert again['home']['has_access'] is True
    back, answer = enter(api, again['invitation'])
    assert answer.json()['member']['admin'] is True
    assert [r['id'] for r in back.get('/api/v1/receipts').json()] == [kept]
    assert enter(api, code)[1].status_code == 401


def test_new_link_moves_only_the_owner(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    row, code = create(admin)
    brother, _ = enter(api, code)
    _, link = invite(brother)
    partner, _ = enter(api, link)
    new = admin.post(f"{HOMES}/{row['id']}/link").json()['invitation']
    assert not inside(brother) and inside(partner) and enter(api, code)[1].status_code == 401
    assert inside(enter(api, new)[0])


def test_expired_unopened_link_is_shown_as_no_access(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    _, code = create(admin)
    with api.state.sessions.begin() as session:
        session.execute(update(FamilyMember).where(FamilyMember.link_sha256 == digest(code))
                        .values(link_expires_at=datetime.now(timezone.utc) - timedelta(minutes=1)))
    assert admin.get(HOMES).json()['homes'][0]['has_access'] is False


@pytest.mark.parametrize('body', [{'name': '', 'owner': 'A'}, {'name': 'A', 'owner': ' '}, {'name': 'x' * 61, 'owner': 'A'},
                                  {'name': 'A'}, {'name': 'A', 'owner': 'B', 'family_id': str(uuid.uuid4())}])
def test_invalid_homes_create_nothing(home, body):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    assert admin.post(HOMES, json=body).status_code == 422
    with api.state.sessions() as session:
        assert len(session.scalars(select(Family.id)).all()) == 1


def test_number_of_homes_is_bounded(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    for number in range(20):
        create(admin, f'Casa {number}')
    assert admin.post(HOMES, json={'name': 'Otra', 'owner': 'Otra'}).status_code == 409
    with api.state.sessions() as session:
        assert len(session.scalars(select(Family.id)).all()) == 21


def test_released_database_gains_only_the_new_table(tmp_path):
    engine = create_db_engine(f'sqlite:///{tmp_path}/old.db')
    Base.metadata.create_all(engine, tables=[t for name, t in Base.metadata.tables.items() if name != 'family_homes'])
    assert initialize_database(engine) == {'status': 'current'}
    with engine.connect() as connection:
        assert connection.execute(select(FamilyHome.family_id)).all() == []
    engine.dispose()
