"""Homes that people register themselves from one shared link. Synthetic people only."""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, update

from app.core.auth import issue_family_token
from app.infrastructure.db.migrations import initialize_database
from app.infrastructure.db.orm import Base, Family, FamilyMember, SignupLink
from app.infrastructure.db.session import create_db_engine
from tests.test_family_access import CODE, SECRET, device, digest, enter, home, inside, invite  # noqa: F401

HOMES = '/api/v1/access/homes'
SIGNUP = '/api/v1/access/signup'
BETA = '/api/v1/access/signup-link'


def beta(admin):
    answer = admin.post(BETA)
    assert answer.status_code == 201, answer.text
    return answer.json()['invitation']


def create(api, admin, owner='Hermano sintético', name='Casa sintética B', link=None):
    """A stranger opens the shared link: returns the operator's row, the personal link and the device."""
    phone, known = device(api), {row['id'] for row in admin.get(HOMES).json()['homes']}
    answer = phone.post(SIGNUP, json={'invitation': link or beta(admin), 'name': owner, 'home': name})
    assert answer.status_code == 201, answer.text
    row = next(row for row in admin.get(HOMES).json()['homes'] if row['id'] not in known)
    return row, answer.json()['invitation'], phone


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
    shared = beta(admin)
    brother = device(api)
    assert brother.post(SIGNUP + '/check', json={'invitation': shared}).status_code == 204
    assert not inside(brother) and admin.get(HOMES).json()['homes'] == []
    answer = brother.post(SIGNUP, json={'invitation': shared, 'name': '  Hermano ', 'home': 'Casa de   prueba'})
    assert answer.status_code == 201 and answer.json()['member'] == {'name': 'Hermano', 'admin': True}
    assert inside(brother) and brother.get('/api/v1/access/session').json()['member'] == {'name': 'Hermano', 'admin': True}
    row = admin.get(HOMES).json()['homes'][0]
    assert (row['name'], row['owner'], row['devices'], row['has_access']) == ('Casa de prueba', 'Hermano', 1, True)
    # The personal link opens the same home on another phone.
    assert enter(api, answer.json()['invitation'])[1].json()['member'] == {'name': 'Hermano', 'admin': True}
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
    _, code, brother = create(api, admin)
    person, link = invite(brother, 'Cuñada sintética')
    partner, answer = enter(api, link)
    assert answer.json()['member'] == {'name': 'Cuñada sintética', 'admin': False}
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
    row, code, _ = create(api, admin)
    _, link = invite(admin)
    bearer = device(api)
    bearer.headers['Authorization'] = 'Bearer ' + issue_family_token(SECRET, family_id)
    for client, status in ((enter(api, code)[0], 403), (enter(api, link)[0], 403), (bearer, 403), (device(api), 401)):
        assert client.get(HOMES).status_code == status
        for method in (client.get, client.post, client.delete):
            assert method(BETA).status_code == status
        assert client.post(f"{HOMES}/{row['id']}/link").status_code == status
        assert client.delete(f"{HOMES}/{row['id']}").status_code == status
    # The operator's own family and unknown ids are not homes.
    for unknown in (family_id, uuid.uuid4()):
        assert admin.delete(f'{HOMES}/{unknown}').status_code == 404
        assert admin.post(f'{HOMES}/{unknown}/link').status_code == 404


def test_list_shows_no_private_data(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    _, code, brother = create(api, admin)
    invite(brother, 'Persona privada')
    buy(brother, 'PRIVATE PURCHASE')
    answer = admin.get(HOMES)
    assert set(answer.json()['homes'][0]) == {'id', 'name', 'owner', 'devices', 'last_seen_at', 'has_access'}
    assert answer.json()['homes'][0]['devices'] == 1 and answer.json()['homes'][0]['has_access'] is True
    assert 'Persona privada' not in answer.text and 'PRIVATE' not in answer.text and code not in answer.text


def test_closing_a_home_stops_everyone_there_and_keeps_its_data(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    row, code, brother = create(api, admin)
    _, _, sister = create(api, admin, 'Hermana sintética')
    _, link = invite(brother)
    _, unopened = invite(brother, 'Sin abrir')
    partner, _ = enter(api, link)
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
    row, code, brother = create(api, admin)
    _, link = invite(brother)
    partner, _ = enter(api, link)
    new = admin.post(f"{HOMES}/{row['id']}/link").json()['invitation']
    assert not inside(brother) and inside(partner) and enter(api, code)[1].status_code == 401
    assert inside(enter(api, new)[0])


def test_renewed_link_left_unopened_is_shown_as_no_access(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    row, _, _ = create(api, admin)
    code = admin.post(f"{HOMES}/{row['id']}/link").json()['invitation']
    with api.state.sessions.begin() as session:
        session.execute(update(FamilyMember).where(FamilyMember.link_sha256 == digest(code))
                        .values(link_expires_at=datetime.now(timezone.utc) - timedelta(minutes=1)))
    assert admin.get(HOMES).json()['homes'][0]['has_access'] is False


def refused(api, link):
    phone = device(api)
    answers = (phone.post(SIGNUP + '/check', json={'invitation': link}),
               phone.post(SIGNUP, json={'invitation': link, 'name': 'A', 'home': 'B'}))
    return [answer.status_code for answer in answers] == [401, 401] and not inside(phone)


def test_shared_link_only_registers_and_can_be_changed_or_turned_off(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    assert admin.get(BETA).json() == {'active': False, 'expires_at': None}
    first = beta(admin)
    shown = admin.get(BETA)
    assert shown.json()['active'] is True and shown.json()['expires_at'] and first not in shown.text
    assert enter(api, first)[1].status_code == 401  # It opens no existing home.
    _, personal, brother = create(api, admin, link=first)
    assert refused(api, personal) and refused(api, CODE) and refused(api, 'z' * 43)
    second = beta(admin)
    assert refused(api, first)
    _, _, sister = create(api, admin, 'Hermana sintética', link=second)
    assert admin.delete(BETA).status_code == 204 and admin.delete(BETA).status_code == 204
    assert refused(api, second) and admin.get(BETA).json()['active'] is False
    assert inside(brother) and inside(sister)
    third = beta(admin)
    with api.state.sessions.begin() as session:
        assert session.scalar(select(SignupLink.link_sha256)) == digest(third)
        session.execute(update(SignupLink).values(expires_at=datetime.now(timezone.utc) - timedelta(minutes=1)))
    assert refused(api, third) and admin.get(BETA).json()['active'] is False


def test_someone_already_inside_does_not_register_twice(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    link = beta(admin)
    _, _, brother = create(api, admin, link=link)
    for phone in (brother, admin):
        assert phone.post(SIGNUP, json={'invitation': link, 'name': 'A', 'home': 'B'}).status_code == 409
    assert len(admin.get(HOMES).json()['homes']) == 1


def test_wrong_shared_links_share_the_attempt_limit(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    link, phone = beta(admin), device(api)
    for _ in range(10):
        phone.post(SIGNUP + '/check', json={'invitation': 'z' * 43})
        phone.post(SIGNUP, json={'invitation': 'z' * 43, 'name': 'A', 'home': 'B'})
    assert phone.post(SIGNUP + '/check', json={'invitation': link}).status_code == 429
    assert enter(api, CODE)[1].status_code == 429


def test_owner_can_get_another_personal_link(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    _, code, brother = create(api, admin)
    partner, _ = enter(api, invite(brother)[1])
    answer = brother.post('/api/v1/access/home/link')
    assert answer.status_code == 200 and inside(brother)
    assert enter(api, code)[1].status_code == 401
    # Saved for later: it does not expire while the owner is already inside.
    assert admin.get(HOMES).json()['homes'][0]['has_access'] is True
    with api.state.sessions() as session:
        saved = session.scalars(select(FamilyMember).where(FamilyMember.link_sha256 == digest(answer.json()['invitation']))).one()
        assert saved.link_expires_at is None
    assert inside(enter(api, answer.json()['invitation'])[0])
    for client, status in ((partner, 403), (admin, 403), (device(api), 401)):
        assert client.post('/api/v1/access/home/link').status_code == status


@pytest.mark.parametrize('body', [{}, {'name': ' ', 'home': 'B'}, {'name': 'A', 'home': ' '}, {'name': 'x' * 61, 'home': 'B'},
                                  {'name': 'A'}, {'name': 'A', 'home': 'B', 'family_id': str(uuid.uuid4())}])
def test_invalid_registration_creates_nothing(home, body):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    assert device(api).post(SIGNUP, json={'invitation': beta(admin), **body}).status_code == 422
    with api.state.sessions() as session:
        assert len(session.scalars(select(Family.id)).all()) == 1


def test_number_of_homes_is_bounded(home):  # noqa: F811
    api, _, _ = home
    admin, _ = enter(api, CODE)
    link = beta(admin)
    for number in range(20):
        create(api, admin, f'Persona {number}', link=link)
    late = device(api)
    assert late.post(SIGNUP, json={'invitation': link, 'name': 'Otra', 'home': 'Otra'}).status_code == 409
    assert not inside(late)
    with api.state.sessions() as session:
        assert len(session.scalars(select(Family.id)).all()) == 21


@pytest.mark.parametrize('table', ['family_homes', 'signup_links'])
def test_released_database_gains_only_the_new_table(tmp_path, table):
    engine = create_db_engine(f'sqlite:///{tmp_path}/old.db')
    Base.metadata.create_all(engine, tables=[t for name, t in Base.metadata.tables.items() if name != table])
    assert initialize_database(engine) == {'status': 'current'}
    with engine.connect() as connection:
        assert connection.execute(select(Base.metadata.tables[table])).all() == []
    engine.dispose()
