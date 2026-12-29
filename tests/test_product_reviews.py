"""Manual product review acceptance (703). SQLite only; all data is synthetic."""
import uuid
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.auth import issue_family_token
from app.infrastructure.db.orm import (
    Family, InventoryEntry, NormalizationReview, Product, ProductAlias,
    ProductPriceHistory, ReceiptLine, Supermarket,
)
from app.main import create_app

SECRET = "synthetic-review-secret-with-at-least-32-characters"
P = "/api/v1"


@pytest.fixture
def ctx():
    app = create_app("sqlite://", SECRET, initialize_schema=True)
    with app.state.sessions.begin() as s:
        a, b = Family(name="Synthetic A"), Family(name="Synthetic B")
        s.add_all([a, b, Supermarket(name="Synthetic shop", parser_key="synthetic"),
                   Supermarket(name="Other shop", parser_key="other")])
        s.flush()
        shared = Product(canonical_name="Plátano sintético", default_unit="kg")
        private = Product(canonical_name="Private to B", family_id=b.id)
        s.add_all([shared, private])
        s.flush()
        ids = dict(a=a.id, b=b.id, shared=shared.id, private=private.id)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield app, client, ids
    app.state.engine.dispose()


def auth(family):
    return {"Authorization": "Bearer " + issue_family_token(SECRET, family)}


def buy(client, family, texts=("QX UNKNOWN",), *, store="synthetic", when="2026-11-07", price="2.00"):
    body = {"supermarket_key": store, "purchase_date": when, "total_vat": "0.00",
            "total_amount": format(Decimal(2 * len(texts)), ".2f"), "pending_fields": [], "overall_confidence": 1,
            "lines": [{"line_number": i, "raw_text": t, "description": t, "quantity": "1", "unit": "unit",
                       "unit_price": price, "line_total": "2.00", "confidence": 1} for i, t in enumerate(texts, 1)]}
    r = client.post(P + "/receipts", json=body, headers={**auth(family), "Idempotency-Key": str(uuid.uuid4())})
    assert r.status_code == 201, r.text
    return r.json()


def pending(client, family):
    r = client.get(P + "/product-reviews", headers=auth(family))
    assert r.status_code == 200, r.text
    return r.json()


def resolve(client, family, review, **body):
    return client.post(f"{P}/product-reviews/{review}/resolve", json=body, headers=auth(family))


def count(app, model, *where):
    with app.state.sessions() as s:
        return s.scalar(select(func.count()).select_from(model).where(*where))


def test_choose_existing_product_updates_every_projection_and_is_learned(ctx):
    app, client, ids = ctx
    buy(client, ids["a"])
    listed = pending(client, ids["a"])
    assert listed["total"] == 1
    item = listed["items"][0]
    assert {k: item[k] for k in ("text", "store", "unit", "occurrences", "last_purchase")} == {
        "text": "QX UNKNOWN", "store": "Synthetic shop", "unit": "unit", "occurrences": 1, "last_purchase": "2026-11-07"}
    r = resolve(client, ids["a"], item["id"], product_id=str(ids["shared"]))
    assert r.status_code == 200, r.text
    assert r.json() == {"product": {"id": str(ids["shared"]), "name": "Plátano sintético", "unit": "kg"}, "resolved": 1}
    assert pending(client, ids["a"]) == {"total": 0, "items": []}
    with app.state.sessions() as s:
        line = s.scalars(select(ReceiptLine)).one()
        assert (line.product_id, line.match_type, line.description) == (ids["shared"], "manual", "QX UNKNOWN")
        assert s.scalars(select(InventoryEntry)).one().product_id == ids["shared"]
        price = s.scalars(select(ProductPriceHistory)).one()
        assert (price.product_id, price.family_id, price.unit_price) == (ids["shared"], ids["a"], Decimal("2.0000"))
        alias = s.scalars(select(ProductAlias)).one()
        assert (alias.product_id, alias.family_id, alias.match_type) == (ids["shared"], ids["a"], "manual")
        assert alias.supermarket_id is not None
    again = buy(client, ids["a"], when="2026-11-08")
    assert again["lines"][0]["product_id"] == str(ids["shared"])
    assert pending(client, ids["a"])["total"] == 0


def test_new_product_is_private_and_existing_name_is_reused(ctx):
    app, client, ids = ctx
    buy(client, ids["a"], ("QX ONE", "ZW TWO", "KJ THREE"))
    by_text = {i["text"]: i["id"] for i in pending(client, ids["a"])["items"]}
    first = resolve(client, ids["a"], by_text["QX ONE"], new_product={"name": "  Pasta   Ñam ", "unit": "kg"})
    assert first.status_code == 200, first.text
    assert first.json()["product"]["name"] == "Pasta Ñam"
    second = resolve(client, ids["a"], by_text["ZW TWO"], new_product={"name": "pasta ñam", "unit": "kg"})
    assert second.json()["product"]["id"] == first.json()["product"]["id"]
    third = resolve(client, ids["a"], by_text["KJ THREE"], new_product={"name": "Private to B", "unit": "unit"})
    assert third.status_code == 200 and third.json()["product"]["id"] != str(ids["private"])
    assert count(app, Product, Product.family_id == ids["a"]) == 2
    names = lambda f: {p["name"] for p in client.get(P + "/products", headers=auth(f)).json()["items"]}
    assert "Pasta Ñam" in names(ids["a"]) and "Pasta Ñam" not in names(ids["b"])


def test_same_text_and_store_are_resolved_together_but_other_store_is_not(ctx):
    app, client, ids = ctx
    buy(client, ids["a"], ("QX UNKNOWN", "QX UNKNOWN"))
    buy(client, ids["a"], when="2026-11-09")
    buy(client, ids["a"], store="other")
    buy(client, ids["b"])
    items = {i["store"]: i for i in pending(client, ids["a"])["items"]}
    assert (items["Synthetic shop"]["occurrences"], items["Synthetic shop"]["last_purchase"]) == (3, "2026-11-09")
    assert resolve(client, ids["a"], items["Synthetic shop"]["id"], product_id=str(ids["shared"])).json()["resolved"] == 3
    assert [i["store"] for i in pending(client, ids["a"])["items"]] == ["Other shop"]
    assert pending(client, ids["b"])["total"] == 1
    assert count(app, ProductAlias) == 1 and count(app, ProductPriceHistory) == 3


def test_retry_is_harmless_and_different_answer_conflicts(ctx):
    app, client, ids = ctx
    buy(client, ids["a"], ("QX ONE", "ZW TWO"))
    by_text = {i["text"]: i["id"] for i in pending(client, ids["a"])["items"]}
    new = {"name": "Synthetic oats", "unit": "kg"}
    for review, answer in ((by_text["QX ONE"], {"product_id": str(ids["shared"])}), (by_text["ZW TWO"], {"new_product": new})):
        first = resolve(client, ids["a"], review, **answer)
        retry = resolve(client, ids["a"], review, **answer)
        assert (first.status_code, retry.status_code) == (200, 200)
        assert retry.json() == {**first.json(), "resolved": 0}
    before = [count(app, m) for m in (Product, ProductAlias, ProductPriceHistory)]
    assert resolve(client, ids["a"], by_text["QX ONE"], new_product=new).status_code == 409
    assert resolve(client, ids["a"], by_text["ZW TWO"], product_id=str(ids["shared"])).status_code == 409
    assert resolve(client, ids["a"], by_text["QX ONE"], new_product={"name": "Never stored", "unit": "kg"}).status_code == 409
    assert before == [count(app, m) for m in (Product, ProductAlias, ProductPriceHistory)]


def test_other_family_cannot_see_or_use_private_rows(ctx):
    app, client, ids = ctx
    buy(client, ids["a"])
    review = pending(client, ids["a"])["items"][0]["id"]
    assert pending(client, ids["b"])["total"] == 0
    assert resolve(client, ids["b"], review, product_id=str(ids["shared"])).status_code == 404
    assert resolve(client, ids["a"], review, product_id=str(ids["private"])).status_code == 404
    assert resolve(client, ids["a"], review, product_id=str(uuid.uuid4())).status_code == 404
    assert resolve(client, ids["a"], str(uuid.uuid4()), product_id=str(ids["shared"])).status_code == 404
    assert client.get(P + "/products?q=private", headers=auth(ids["a"])).json()["items"] == []
    assert pending(client, ids["a"])["total"] == 1
    assert count(app, ProductAlias) == count(app, ProductPriceHistory) == 0


def test_pending_receipt_lines_wait_for_confirmation(ctx):
    app, client, ids = ctx
    buy(client, ids["a"], when=None)
    assert pending(client, ids["a"])["total"] == 0
    with app.state.sessions() as s:
        review = s.scalars(select(NormalizationReview.id)).one()
    assert resolve(client, ids["a"], str(review), product_id=str(ids["shared"])).status_code == 404


def test_line_without_unit_price_or_known_store_is_learned_without_price(ctx):
    app, client, ids = ctx
    buy(client, ids["a"], price=None, store="unlisted")
    item = pending(client, ids["a"])["items"][0]
    assert item["store"] is None
    assert resolve(client, ids["a"], item["id"], product_id=str(ids["shared"])).status_code == 200
    assert count(app, ProductAlias, ProductAlias.supermarket_id.is_(None)) == 1
    assert count(app, ProductPriceHistory) == 0


def test_manual_answer_replaces_a_previously_learned_name(ctx):
    app, client, ids = ctx
    buy(client, ids["a"])
    item = pending(client, ids["a"])["items"][0]
    with app.state.sessions.begin() as s:
        old = Product(canonical_name="Older guess", family_id=ids["a"])
        s.add(old)
        s.flush()
        shop = s.scalars(select(Supermarket).where(Supermarket.parser_key == "synthetic")).one()
        s.add(ProductAlias(product_id=old.id, family_id=ids["a"], supermarket_id=shop.id,
                           alias_text="QX UNKNOWN", match_type="fuzzy"))
    assert resolve(client, ids["a"], item["id"], product_id=str(ids["shared"])).status_code == 200
    with app.state.sessions() as s:
        alias = s.scalars(select(ProductAlias)).one()
        assert (alias.product_id, alias.match_type) == (ids["shared"], "manual")


@pytest.mark.parametrize("body", [
    {}, {"product_id": None}, {"product_id": "nope"}, {"new_product": {"name": "   ", "unit": "kg"}},
    {"new_product": {"name": "x" * 201, "unit": "kg"}}, {"new_product": {"name": "x", "unit": "g"}},
    {"new_product": {"name": "x\x00y", "unit": "kg"}},
    {"product_id": "00000000-0000-0000-0000-000000000001", "new_product": {"name": "x", "unit": "kg"}},
    {"product_id": "00000000-0000-0000-0000-000000000001", "family_id": "x"},
])
def test_invalid_answers_are_rejected_without_changes(ctx, body):
    app, client, ids = ctx
    buy(client, ids["a"])
    review = pending(client, ids["a"])["items"][0]["id"]
    assert resolve(client, ids["a"], review, **body).status_code == 422
    assert pending(client, ids["a"])["total"] == 1


def test_failure_rolls_everything_back(ctx, monkeypatch):
    from app.application import product_reviews
    app, client, ids = ctx
    buy(client, ids["a"], ("QX UNKNOWN", "QX UNKNOWN"))
    review = pending(client, ids["a"])["items"][0]["id"]
    original, calls = product_reviews.apply_manual_match, []

    def fail_second(*args):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("synthetic failure")
        return original(*args)
    monkeypatch.setattr(product_reviews, "apply_manual_match", fail_second)
    assert resolve(client, ids["a"], review, new_product={"name": "Lost", "unit": "kg"}).status_code == 500
    assert pending(client, ids["a"])["items"][0]["occurrences"] == 2
    assert count(app, Product, Product.canonical_name == "Lost") == 0
    assert count(app, ProductAlias) == count(app, ProductPriceHistory) == 0
    assert count(app, InventoryEntry, InventoryEntry.product_id.is_not(None)) == 0


def test_product_search_ignores_accents_and_case_and_respects_limit(ctx):
    _, client, ids = ctx
    search = lambda q: client.get(P + "/products", params=q, headers=auth(ids["b"])).json()["items"]
    assert [p["name"] for p in search({"q": "PLATANO"})] == ["Plátano sintético"]
    assert len(search({})) == 2 and len(search({"limit": 1})) == 1
    assert client.get(P + "/products?limit=51", headers=auth(ids["b"])).status_code == 422


def test_pagination_keeps_total(ctx):
    _, client, ids = ctx
    buy(client, ids["a"], ("QX ONE", "ZW TWO", "KJ THREE"))
    pages = [client.get(f"{P}/product-reviews?limit=2&offset={o}", headers=auth(ids["a"])).json() for o in (0, 2)]
    assert [p["total"] for p in pages] == [3, 3]
    assert len({i["id"] for p in pages for i in p["items"]}) == 3


def test_every_route_needs_a_provisioned_family(ctx):
    _, client, ids = ctx
    paths = [("GET", "/product-reviews"), ("GET", "/products"), ("POST", f"/product-reviews/{uuid.uuid4()}/resolve")]
    for method, path in paths:
        body = {"product_id": str(ids["shared"])} if method == "POST" else None
        assert client.request(method, P + path, json=body).status_code == 401
        assert client.request(method, P + path, json=body, headers=auth(uuid.uuid4())).status_code == 403


def test_known_chain_is_created_once_and_keeps_answers_apart(ctx):
    app, client, ids = ctx
    for store in ("lidl", "lidl", "mercadona"):
        buy(client, ids["a"], store=store)
    items = {i["store"]: i for i in pending(client, ids["a"])["items"]}
    assert set(items) == {"Lidl", "Mercadona"} and items["Lidl"]["occurrences"] == 2
    assert count(app, Supermarket, Supermarket.parser_key == "lidl") == 1
    assert resolve(client, ids["a"], items["Lidl"]["id"], product_id=str(ids["shared"])).status_code == 200
    assert count(app, ProductPriceHistory, ProductPriceHistory.supermarket_id.is_(None)) == 0
    buy(client, ids["a"], store="lidl")
    buy(client, ids["a"], store="mercadona")
    assert [(i["store"], i["occurrences"]) for i in pending(client, ids["a"])["items"]] == [("Mercadona", 2)]


def test_answer_without_store_never_applies_to_an_identified_store(ctx):
    app, client, ids = ctx
    buy(client, ids["a"], store="unlisted")
    review = pending(client, ids["a"])["items"][0]["id"]
    assert resolve(client, ids["a"], review, product_id=str(ids["shared"])).status_code == 200
    buy(client, ids["a"], store="unlisted")
    assert pending(client, ids["a"])["total"] == 0
    buy(client, ids["a"], ("QX UNKNOWN", "QX UNKNOWM"))
    assert {i["store"] for i in pending(client, ids["a"])["items"]} == {"Synthetic shop"}
    assert pending(client, ids["a"])["total"] == 2


@pytest.mark.parametrize("guess_first", [True, False])
def test_manual_answer_wins_over_a_concurrently_learned_guess(ctx, guess_first):
    from app.infrastructure.normalization.matchers import ExactMatcher
    app, client, ids = ctx
    low, high = uuid.UUID(int=1), uuid.UUID(int=2)
    with app.state.sessions.begin() as s:
        guess = Product(canonical_name="Guess", family_id=ids["a"])
        s.add(guess)
        s.flush()
        shop = s.scalars(select(Supermarket).where(Supermarket.parser_key == "synthetic")).one()
        common = dict(family_id=ids["a"], supermarket_id=shop.id, alias_text="QX UNKNOWN")
        s.add_all([ProductAlias(id=low if guess_first else high, product_id=guess.id, match_type="fuzzy", **common),
                   ProductAlias(id=high if guess_first else low, product_id=ids["shared"], match_type="manual", **common)])
        s.flush()
        assert ExactMatcher(s).match("QX UNKNOWN", shop.id, ids["a"]).product_id == ids["shared"]


def test_same_text_in_other_case_is_one_doubt(ctx):
    app, client, ids = ctx
    buy(client, ids["a"], ("QX UNKNOWN", "Qx Unknown"))
    (item,) = pending(client, ids["a"])["items"]
    assert item["occurrences"] == 2
    assert resolve(client, ids["a"], item["id"], product_id=str(ids["shared"])).json()["resolved"] == 2
    assert count(app, ProductAlias) == 1
