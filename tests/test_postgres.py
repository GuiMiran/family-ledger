"""Real PostgreSQL qualification on an explicitly disposable CI database."""
import os
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from app.core.auth import issue_family_token
from app.main import create_app
from app.infrastructure.db.orm import Base, Family, Receipt, ReceiptLine, ReceiptSubmission, ReceiptEvent, InventoryEntry
from app.infrastructure.db.session import create_db_engine
from app.infrastructure.db.migrations import migrate_database

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="Explicit disposable PostgreSQL TEST_DATABASE_URL required")
SECRET = "synthetic-postgres-test-secret-32-characters"

@pytest.fixture
def pg_app():
    engine = create_db_engine(URL)
    if engine.dialect.name != "postgresql" or not engine.url.database.endswith("_test"):
        pytest.fail("PostgreSQL qualification requires a disposable database name ending in _test")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    app = create_app(URL, SECRET)
    with app.state.sessions.begin() as session:
        family = Family(name="Synthetic PostgreSQL family")
        session.add(family)
        session.flush()
        family_id = family.id
    yield app, family_id
    app.state.engine.dispose()
    Base.metadata.drop_all(engine)
    engine.dispose()

def payload(pending=False):
    return {"supermarket_key": "generic", "purchase_date": None if pending else "2026-11-07",
            "total_amount": "10.00", "total_vat": "0.00", "pending_fields": [],
            "lines": [{"line_number": 1, "raw_text": "SYNTHETIC", "description": "SYNTHETIC",
                       "quantity": "1", "unit": "unit", "line_total": "10.00", "unit_price": "10.00"}]}

def test_postgres_concurrent_create_retry_is_atomic(pg_app):
    app, family_id = pg_app
    headers = {"Authorization": "Bearer " + issue_family_token(SECRET, family_id), "Idempotency-Key": "same-create"}
    def submit(_):
        with TestClient(app) as client:
            response = client.post("/api/v1/receipts", json=payload(), headers=headers)
            assert response.status_code == 201, response.text
            return response.json()["id"]
    with ThreadPoolExecutor(max_workers=4) as workers:
        ids = list(workers.map(submit, range(4)))
    assert len(set(ids)) == 1
    with app.state.sessions() as session:
        for model in (Receipt, ReceiptLine, ReceiptSubmission, ReceiptEvent, InventoryEntry):
            assert session.scalar(select(func.count()).select_from(model)) == 1
    restarted = create_app(URL, SECRET)
    with TestClient(restarted) as client:
        assert client.get("/api/v1/receipts/" + ids[0], headers=headers).status_code == 200
    restarted.state.engine.dispose()

def test_postgres_concurrent_pending_confirmation_once(pg_app):
    app, family_id = pg_app
    auth = {"Authorization": "Bearer " + issue_family_token(SECRET, family_id)}
    with TestClient(app) as client:
        response = client.post("/api/v1/receipts", json=payload(True), headers={**auth, "Idempotency-Key": "pending"})
        assert response.status_code == 201, response.text
        receipt_id = response.json()["id"]
    def confirm(_):
        with TestClient(app) as client:
            response = client.post(f"/api/v1/receipts/{receipt_id}/confirm", json=payload(),
                                   headers={**auth, "Idempotency-Key": "same-confirm"})
            assert response.status_code == 200, response.text
            return response.json()
    with ThreadPoolExecutor(max_workers=4) as workers:
        results = list(workers.map(confirm, range(4)))
    assert all(row["id"] == receipt_id and row["status"] == "confirmed" for row in results)
    with app.state.sessions() as session:
        assert session.scalar(select(func.count()).select_from(Receipt)) == 1
        assert session.scalar(select(func.count()).select_from(ReceiptLine)) == 1
        assert session.scalar(select(func.count()).select_from(ReceiptEvent)) == 1
        assert session.scalar(select(func.count()).select_from(InventoryEntry)) == 1
        assert session.scalar(select(func.count()).select_from(ReceiptSubmission)) == 2


def test_postgres_explicit_legacy_alias_migration_retains_rows(pg_app):
    from app.infrastructure.db.orm import Product, ProductAlias, Supermarket
    app, family_id = pg_app
    with app.state.sessions.begin() as session:
        shop = Supermarket(name='Synthetic migration market', parser_key='makro')
        private = Product(family_id=family_id, canonical_name='Synthetic private')
        shared = Product(canonical_name='Synthetic shared')
        session.add_all([shop,private,shared]); session.flush()
        a = ProductAlias(product_id=private.id,supermarket_id=shop.id,alias_text='PRIVATE LEGACY',match_type='manual')
        b = ProductAlias(product_id=shared.id,supermarket_id=shop.id,alias_text='UNKNOWN LEGACY',match_type='manual')
        session.add_all([a,b]);session.flush();private_id=a.id;unknown_id=b.id
    with app.state.engine.begin() as connection:
        connection.exec_driver_sql('ALTER TABLE product_aliases DROP CONSTRAINT uq_alias_scoped')
        connection.exec_driver_sql('ALTER TABLE product_aliases DROP COLUMN family_id')
        connection.exec_driver_sql('ALTER TABLE product_aliases ADD CONSTRAINT uq_alias_per_market UNIQUE (supermarket_id,alias_text)')
    result = migrate_database(app.state.engine)
    assert result['status'] == 'migrated'
    with app.state.sessions() as session:
        assert session.get(ProductAlias,private_id).family_id == family_id
        quarantined = session.get(ProductAlias,unknown_id).family_id
        assert quarantined is not None and quarantined != family_id
        assert session.scalar(select(func.count()).select_from(ProductAlias)) == 2
    assert migrate_database(app.state.engine)['status'] == 'current'


def test_postgres_shopping_refresh_serializes_family_snapshot(pg_app):
    from datetime import datetime,timezone
    from app.domain.shopping import PriceOffer
    from app.infrastructure.prices import CollectionResult
    from app.infrastructure.db.orm import PriceObservationRow,ShoppingAuditRow,ShoppingProfileRow
    app,family_id=pg_app
    class Source:
        def collect(self,profile):
            offer=PriceOffer(id='synthetic-pg',store='mercadona',product_name='Synthetic whole milk',
                comparison_group='milk_whole_uht',pack_quantity='1',pack_unit='l',price='1',
                source_name='synthetic-pg',source_url='https://mercadona.es/product/synthetic',
                observed_at=datetime.now(timezone.utc),postal_code=profile.postal_code,location_verified=True)
            return CollectionResult([offer],[{'store':'mercadona','status':'observations_received'}])
    app.state.shopping_collector=Source()
    headers={'Authorization':'Bearer '+issue_family_token(SECRET,family_id)}
    from tests.shopping_fixtures import configured_profile
    with TestClient(app) as client:
        assert client.put('/api/v1/shopping/profile',headers=headers,json=configured_profile().model_dump(mode='json')).status_code==200
    def refresh(_):
        with TestClient(app) as client:
            response=client.post('/api/v1/shopping/refresh',headers=headers)
            assert response.status_code==200,response.text
            return response.json()['comparison']['coverage']
    with ThreadPoolExecutor(max_workers=4) as workers:
        assert list(workers.map(refresh,range(4)))==[1]*4
    with app.state.sessions() as session:
        assert session.scalar(select(func.count()).select_from(PriceObservationRow))==1
        assert session.scalar(select(func.count()).select_from(ShoppingAuditRow))==4
    for table in (PriceObservationRow.__table__,ShoppingAuditRow.__table__,ShoppingProfileRow.__table__):
        table.drop(app.state.engine)
    assert migrate_database(app.state.engine)['status']=='current'
    with app.state.sessions() as session:
        assert session.get(Family,family_id).name=='Synthetic PostgreSQL family'

def _reviews(app, family_id, texts):
    from app.infrastructure.db.orm import NormalizationReview
    auth = {"Authorization": "Bearer " + issue_family_token(SECRET, family_id)}
    body = payload()
    body["total_amount"] = f"{10 * len(texts)}.00"
    body["lines"] = [{**body["lines"][0], "line_number": i, "description": text} for i, text in enumerate(texts, 1)]
    with TestClient(app) as client:
        response = client.post("/api/v1/receipts", json=body, headers={**auth, "Idempotency-Key": "reviews"})
        assert response.status_code == 201, response.text
    with app.state.sessions() as session:
        return auth, [str(x) for x in session.scalars(select(NormalizationReview.id).order_by(NormalizationReview.alias_text))]

def test_postgres_concurrent_conflicting_reviews_have_one_winner(pg_app):
    from app.infrastructure.db.orm import Product, ProductAlias, ProductPriceHistory
    app, family_id = pg_app
    auth, (review,) = _reviews(app, family_id, ["SYNTHETIC"])
    def answer(index):
        with TestClient(app) as client:
            return client.post(f"/api/v1/product-reviews/{review}/resolve", headers=auth,
                               json={"new_product": {"name": f"Synthetic {index}", "unit": "unit"}}).status_code
    with ThreadPoolExecutor(max_workers=4) as workers:
        codes = sorted(workers.map(answer, range(4)))
    assert codes == [200, 409, 409, 409]
    with app.state.sessions() as session:
        for model in (Product, ProductAlias, ProductPriceHistory):
            assert session.scalar(select(func.count()).select_from(model)) == 1

def test_postgres_concurrent_reviews_share_one_new_product(pg_app):
    from app.infrastructure.db.orm import Product, ProductAlias
    app, family_id = pg_app
    auth, reviews = _reviews(app, family_id, ["ALPHA QX", "BETA ZW", "GAMMA KJ", "OMEGA TV"])
    def answer(review):
        with TestClient(app) as client:
            return client.post(f"/api/v1/product-reviews/{review}/resolve", headers=auth,
                               json={"new_product": {"name": "Synthetic shared", "unit": "unit"}}).status_code
    with ThreadPoolExecutor(max_workers=4) as workers:
        assert list(workers.map(answer, reviews)) == [200] * 4
    with app.state.sessions() as session:
        assert session.scalar(select(func.count()).select_from(Product)) == 1
        assert session.scalar(select(func.count()).select_from(ProductAlias)) == 4


def test_postgres_concurrent_first_receipts_create_one_chain(pg_app):
    from app.infrastructure.db.orm import Receipt, Supermarket
    app, family_id = pg_app
    def submit(number):
        headers = {"Authorization": "Bearer " + issue_family_token(SECRET, family_id), "Idempotency-Key": f"chain-{number}"}
        with TestClient(app) as client:
            return client.post("/api/v1/receipts", json={**payload(), "supermarket_key": "lidl"}, headers=headers)
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert [r.status_code for r in pool.map(submit, range(8))] == [201] * 8
    with app.state.sessions() as session:
        chain = session.scalars(select(Supermarket).where(Supermarket.parser_key == "lidl")).one()
        assert session.scalar(select(func.count()).select_from(Receipt).where(Receipt.supermarket_id == chain.id)) == 8


def test_postgres_revocation_beats_simultaneous_entries(pg_app, monkeypatch):
    import hashlib
    import time
    app, family_id = pg_app
    code = "synthetic-postgres-operator-link-1234567890"
    monkeypatch.setenv("FAMILY_INVITE_SHA256", hashlib.sha256(code.encode()).hexdigest())
    monkeypatch.setenv("FAMILY_INVITE_EXPIRES_AT", str(time.time() + 600))
    monkeypatch.setenv("FAMILY_BOOTSTRAP_ID", str(family_id))
    api = create_app(URL, SECRET)

    def enter(value):
        client = TestClient(api, base_url="https://testserver", headers={"X-Family-Ledger": "app"})
        return client, client.post("/api/v1/access/exchange", json={"invitation": value}).status_code

    with ThreadPoolExecutor(max_workers=4) as workers:
        admins = list(workers.map(enter, [code] * 4))
    assert [status for _, status in admins] == [200] * 4
    admin = admins[0][0]
    assert len(admin.get("/api/v1/access/members").json()["members"]) == 1
    for _ in range(5):
        created = admin.post("/api/v1/access/members", json={"name": "Synthetic person"}).json()
        path = f"/api/v1/access/members/{created['member']['id']}/link"
        with ThreadPoolExecutor(max_workers=5) as workers:
            entries = [workers.submit(enter, created["invitation"]) for _ in range(4)]
            assert workers.submit(admin.post, path).result().status_code == 200
        for client, status in (entry.result() for entry in entries):
            assert status in (200, 401)
            assert client.get("/api/v1/receipts").status_code == 401
    api.state.engine.dispose()


def _ai_families(app, count):
    from app.application import ai_settings
    with app.state.sessions.begin() as session:
        families = [Family(name=f"Synthetic {i}") for i in range(count)]
        session.add_all(families)
        session.flush()
        for family in families:
            ai_settings.change(session, family.id, True)
        return [family.id for family in families]


def _ai_reserve(app, config, family):
    from app.application import ai_budget
    try:
        with app.state.sessions.begin() as session:
            return ai_budget.reserve(session, config, family, input_tokens=10_000, output_tokens=2_000).id
    except (ai_budget.AILimitReached, ai_budget.AIBusy) as refused:
        return type(refused).__name__


def test_postgres_simultaneous_families_never_pass_the_service_limit(pg_app):
    from app.application.ai_budget import AIConfig
    from app.infrastructure.db.orm import AIBudget, AICall
    app, _ = pg_app
    families = _ai_families(app, 12)
    config = AIConfig(model="claude-sonnet-5-6", family_limit=1_000_000, service_limit=5 * 40_000 + 39_999)
    with ThreadPoolExecutor(max_workers=12) as workers:
        results = list(workers.map(lambda family: _ai_reserve(app, config, family), families))
    assert results.count("AILimitReached") == 7
    with app.state.sessions() as session:
        assert session.scalar(select(func.count()).select_from(AICall)) == 5
        assert session.scalar(select(AIBudget.committed_micros).where(AIBudget.scope == "service")) == 200_000
        assert session.scalar(select(func.sum(AIBudget.committed_micros)).where(AIBudget.scope != "service")) == 200_000


def test_postgres_two_screens_make_one_reservation(pg_app):
    from app.application.ai_budget import AIConfig
    app, _ = pg_app
    (family,) = _ai_families(app, 1)
    config = AIConfig(model="claude-sonnet-5-6", family_limit=1_000_000, service_limit=5_000_000)
    with ThreadPoolExecutor(max_workers=8) as workers:
        results = list(workers.map(lambda _: _ai_reserve(app, config, family), range(8)))
    assert results.count("AIBusy") == 7


def test_postgres_reserving_and_settling_together_keeps_the_total(pg_app):
    from app.application import ai_budget
    from app.infrastructure.db.orm import AIBudget
    app, _ = pg_app
    config = ai_budget.AIConfig(model="claude-sonnet-5-6", family_limit=1_000_000, service_limit=5_000_000)
    def rounds(family):
        for _ in range(5):
            call = _ai_reserve(app, config, family)
            with app.state.sessions.begin() as session:
                ai_budget.settle(session, call, input_tokens=5_000, output_tokens=1_000)
    families = _ai_families(app, 6)
    with ThreadPoolExecutor(max_workers=6) as workers:
        list(workers.map(rounds, families))
    with app.state.sessions() as session:
        totals = dict(session.execute(select(AIBudget.scope, AIBudget.committed_micros)).all())
    assert totals == {"service": 600_000, **{str(family): 100_000 for family in families}}


def test_postgres_closing_a_home_beats_simultaneous_entries_and_invites(pg_app, monkeypatch):
    import hashlib
    import time
    from app.infrastructure.db.orm import AccessSession, FamilyMember
    _, family_id = pg_app
    code = "synthetic-postgres-operator-link-1234567890"
    monkeypatch.setenv("FAMILY_INVITE_SHA256", hashlib.sha256(code.encode()).hexdigest())
    monkeypatch.setenv("FAMILY_INVITE_EXPIRES_AT", str(time.time() + 600))
    monkeypatch.setenv("FAMILY_BOOTSTRAP_ID", str(family_id))
    api = create_app(URL, SECRET)

    def enter(value):
        client = TestClient(api, base_url="https://testserver", headers={"X-Family-Ledger": "app"})
        return client, client.post("/api/v1/access/exchange", json={"invitation": value}).status_code

    admin = enter(code)[0]
    shared = admin.post("/api/v1/access/signup-link").json()["invitation"]
    for number in range(5):
        owner = TestClient(api, base_url="https://testserver", headers={"X-Family-Ledger": "app"})
        made = owner.post("/api/v1/access/signup", json={"invitation": shared, "name": "Owner", "home": f"Home {number}"}).json()
        home_id = next(row["id"] for row in admin.get("/api/v1/access/homes").json()["homes"] if row["name"] == f"Home {number}")
        person = owner.post("/api/v1/access/members", json={"name": "Person"}).json()["invitation"]
        with ThreadPoolExecutor(max_workers=6) as workers:
            entries = [workers.submit(enter, value) for value in (person, made["invitation"], person)]
            invites = [workers.submit(owner.post, "/api/v1/access/members", json={"name": "Late"}) for _ in range(2)]
            assert workers.submit(admin.delete, f"/api/v1/access/homes/{home_id}").result().status_code == 204
        for client, status in (entry.result() for entry in entries):
            assert status in (200, 401)
            assert client.get("/api/v1/receipts").status_code == 401
        for answer in (item.result() for item in invites):
            assert answer.status_code in (201, 401, 403)
            if answer.status_code == 201:
                assert enter(answer.json()["invitation"])[1] == 401
    with api.state.sessions() as session:
        assert session.scalar(select(func.count()).select_from(AccessSession)) == 1
        assert session.scalar(select(func.count()).select_from(FamilyMember)) == 6
    api.state.engine.dispose()


def test_postgres_preview_offers_real_doubts_and_approves_them(pg_app, monkeypatch):
    # The receipt service stores an empty proposal as JSON null here, unlike in SQLite.
    from app.application import ai_preview, ai_settings
    monkeypatch.setenv("PRODUCT_AI_ENABLED", "1")
    _, family_id = pg_app
    app = create_app(URL, SECRET, ai_provider=object())
    with app.state.sessions.begin() as session:
        ai_settings.change(session, family_id, True)
    headers = {"Authorization": "Bearer " + issue_family_token(SECRET, family_id), "Idempotency-Key": "preview"}
    with TestClient(app) as client:
        assert client.post("/api/v1/receipts", json=payload(), headers=headers).status_code == 201
        shown = client.post("/api/v1/product-suggestions/preview", headers=headers).json()
    assert [item["text"] for item in shown["items"]] == ["SYNTHETIC"]
    with app.state.sessions() as session:
        assert [item.text for item in ai_preview.approve(session, family_id, shown["fingerprint"])] == ["SYNTHETIC"]
    app.state.engine.dispose()


def test_postgres_two_equal_sends_make_one_call(pg_app, monkeypatch):
    import time
    from app.application import ai_settings
    from app.domain.suggestions import Prepared, Reply, SuggestionProvider
    from app.infrastructure.db.orm import AICall
    calls = []

    class Slow(SuggestionProvider):
        def prepare(self, model, payload):
            return Prepared({}, 1_000, 1_000)

        def send(self, prepared):
            # Another connection already sees the committed reservation.
            with app.state.sessions() as other:
                calls.append(list(other.scalars(select(AICall.status))))
            time.sleep(0.2)
            return Reply({"answers": [{"line": "L1", "product": None, "new_name": "Avena"}]}, 100, 100)
    monkeypatch.setenv("PRODUCT_AI_ENABLED", "1")
    _, family_id = pg_app
    app = create_app(URL, SECRET, ai_provider=Slow())
    with app.state.sessions.begin() as session:
        ai_settings.change(session, family_id, True)
    headers = {"Authorization": "Bearer " + issue_family_token(SECRET, family_id), "Idempotency-Key": "send"}
    with TestClient(app) as client:
        assert client.post("/api/v1/receipts", json=payload(), headers=headers).status_code == 201
        shown = client.post("/api/v1/product-suggestions/preview", headers=headers).json()
        body = {"fingerprint": shown["fingerprint"]}
        def send(wait):
            time.sleep(wait)
            return client.post("/api/v1/product-suggestions", json=body, headers=headers).status_code
        with ThreadPoolExecutor(max_workers=6) as workers:
            codes = list(workers.map(send, [0, 0, 0, 0.05, 0.1, 0.4]))
        assert codes.count(200) == 1 and set(codes) <= {200, 409, 423} and codes[-1] == 409
        proposal = client.get("/api/v1/product-reviews", headers=headers).json()["items"][0]["proposal"]
    assert calls == [["in_flight"]] and proposal == {"kind": "new", "name": "Avena"}
    with app.state.sessions() as session:
        assert list(session.scalars(select(AICall.status))) == ["settled"]
    app.state.engine.dispose()


def test_postgres_simultaneous_registrations_never_pass_the_limit(pg_app, monkeypatch):
    import hashlib
    import time
    from app.infrastructure.db.orm import AccessSession, Family, FamilyHome
    _, family_id = pg_app
    code = "synthetic-postgres-operator-link-1234567890"
    monkeypatch.setenv("FAMILY_INVITE_SHA256", hashlib.sha256(code.encode()).hexdigest())
    monkeypatch.setenv("FAMILY_INVITE_EXPIRES_AT", str(time.time() + 600))
    monkeypatch.setenv("FAMILY_BOOTSTRAP_ID", str(family_id))
    api = create_app(URL, SECRET)

    def phone():
        return TestClient(api, base_url="https://testserver", headers={"X-Family-Ledger": "app"})

    admin = phone()
    assert admin.post("/api/v1/access/exchange", json={"invitation": code}).status_code == 200
    with ThreadPoolExecutor(max_workers=4) as workers:
        answers = list(workers.map(lambda _: admin.post("/api/v1/access/signup-link"), range(4)))
    assert {answer.status_code for answer in answers} == {201}
    shared = admin.post("/api/v1/access/signup-link").json()["invitation"]
    with api.state.sessions() as session:
        before = session.scalar(select(func.count()).select_from(Family))

    def register(number):
        return phone().post("/api/v1/access/signup", json={"invitation": shared, "name": "P", "home": f"H{number}"}).status_code

    with ThreadPoolExecutor(max_workers=8) as workers:
        statuses = list(workers.map(register, range(26)))
    assert sorted(set(statuses)) == [201, 409] and statuses.count(201) == 20
    with api.state.sessions() as session:
        assert session.scalar(select(func.count()).select_from(FamilyHome)) == 20
        assert session.scalar(select(func.count()).select_from(Family)) == before + 20
        assert session.scalar(select(func.count()).select_from(AccessSession)) == 21
    api.state.engine.dispose()


def test_postgres_family_lock_does_not_deadlock_with_someone_entering(pg_app):
    """Entering holds the person and may need the family's key; closing holds the family and then wants the person."""
    from sqlalchemy import text
    from app.application import family_access
    app, family_id = pg_app
    with app.state.sessions.begin() as closing:
        family_access.lock_family(closing, family_id)
        with app.state.sessions.begin() as entering:
            entering.execute(text("SET LOCAL lock_timeout = '2s'"))
            entering.execute(text("SELECT 1 FROM families WHERE id = :id FOR KEY SHARE"), {"id": family_id})
        with app.state.sessions() as other:  # Two access changes still exclude each other.
            other.execute(text("SET LOCAL lock_timeout = '200ms'"))
            with pytest.raises(Exception, match="lock timeout"):
                family_access.lock_family(other, family_id)


def test_postgres_simultaneous_deletes_and_product_answers_do_not_break(pg_app):
    app, family_id = pg_app
    def auth(key="x"):
        return {"Authorization": "Bearer " + issue_family_token(SECRET, family_id), "Idempotency-Key": key}
    with TestClient(app, raise_server_exceptions=False) as client:
        for turn in range(5):
            receipt = client.post("/api/v1/receipts", json=payload(), headers=auth(f"delete-{turn}")).json()["id"]
            found = client.get("/api/v1/product-reviews", headers=auth()).json()["items"]
            def remove(_):
                return client.delete(f"/api/v1/receipts/{receipt}", headers=auth()).status_code
            def answer(_):
                return client.post(f"/api/v1/product-reviews/{found[0]['id']}/resolve", headers=auth(),
                                   json={"new_product": {"name": "Producto sintético", "unit": "unit"}}).status_code if found else 404
            with ThreadPoolExecutor(max_workers=3) as workers:
                jobs = [workers.submit(remove, 0), workers.submit(answer, 0), workers.submit(remove, 1)]
                results = [job.result() for job in jobs]
            assert sorted((results[0], results[2])) == [204, 404], results
            assert results[1] in (200, 404), results
    with app.state.sessions() as session:
        for model in (Receipt, ReceiptLine, ReceiptSubmission, ReceiptEvent, InventoryEntry):
            assert session.scalar(select(func.count()).select_from(model)) == 0
