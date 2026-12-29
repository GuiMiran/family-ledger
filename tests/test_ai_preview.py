"""Personal-data filter and AI preview (707). SQLite and synthetic data only; no provider exists."""
import json
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.application import ai_preview, ai_settings
from app.core.auth import issue_family_token
from app.domain.ai_privacy import MAX_LENGTH, exclusion
from app.infrastructure.db.orm import (
    AIBudget, AICall, AISettings, Base, Family, NormalizationReview, Product, ProductAlias, Receipt,
    ReceiptLine, Supermarket,
)
from app.main import create_app

SECRET = "synthetic-preview-secret-with-at-least-32-characters"
PATH = "/api/v1/product-suggestions/preview"
SAMPLES = json.loads((Path(__file__).parent / "fixtures/ai_privacy_samples.json").read_text())


@pytest.fixture
def ctx(monkeypatch):
    monkeypatch.setenv("PRODUCT_AI_ENABLED", "1")
    app = create_app("sqlite://", SECRET, initialize_schema=True, ai_provider=object())
    with app.state.sessions.begin() as s:
        a, b = Family(name="Synthetic A"), Family(name="Synthetic B")
        shop, other = (Supermarket(name=n, parser_key=n) for n in ("Synthetic shop", "Other shop"))
        s.add_all([a, b, shop, other])
        s.flush()
        ids = dict(a=a.id, b=b.id, shop=shop.id, other=other.id)
        for family in (a, b):
            ai_settings.change(s, family.id, True)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield app, client, ids
    app.state.engine.dispose()


def doubt(app, family, *texts, shop=None, status="confirmed", review="pending", proposal=None):
    """Store unresolved lines, oldest first, without the receipt matcher."""
    with app.state.sessions.begin() as s:
        receipt = Receipt(family_id=family, supermarket_id=shop, status=status)
        s.add(receipt)
        s.flush()
        start = s.scalar(select(func.count()).select_from(NormalizationReview))
        for number, text in enumerate(texts, start):
            line = ReceiptLine(receipt_id=receipt.id, line_number=number, raw_text=text, description=text, line_total=1)
            s.add(line)
            s.flush()
            s.add(NormalizationReview(receipt_line_id=line.id, alias_text=text, supermarket_id=shop, status=review,
                                      ai_proposal=proposal, created_at=receipt.created_at + timedelta(seconds=number)))


def product(app, name, family=None, alias=None, alias_family=None, shop=None):
    with app.state.sessions.begin() as s:
        row = Product(canonical_name=name, family_id=family)
        s.add(row)
        s.flush()
        if alias:
            s.add(ProductAlias(product_id=row.id, family_id=alias_family, supermarket_id=shop, alias_text=alias, match_type="manual"))
        return row.id


def auth(family):
    return {"Authorization": "Bearer " + issue_family_token(SECRET, family)}


def view(client, family):
    r = client.post(PATH, headers=auth(family))
    assert r.status_code == 200, r.text
    return r.json()


def texts(shown):
    return [i["text"] for i in shown["items"]]


def names(shown):
    return [p["name"] for p in shown["products"]]


def approve(app, family, shown, **removed):
    with app.state.sessions() as s:
        return ai_preview.approve(s, family, shown["fingerprint"], **removed)


@pytest.mark.parametrize("text", SAMPLES["personal"])
def test_personal_data_never_passes(text):
    assert exclusion(text) == "private"


@pytest.mark.parametrize("text", SAMPLES["products"])
def test_legitimate_products_pass(text):
    assert exclusion(text) is None


@pytest.mark.parametrize("text", SAMPLES["undetected"])
def test_published_blind_spots_are_still_true(text):
    # Not desired behaviour: the guide tells the family what only their own reading can catch.
    assert exclusion(text) is None


def test_length_is_never_trimmed():
    assert MAX_LENGTH == 120
    assert exclusion("A" * 120) is None
    assert exclusion("A" * 121) == "too_long"
    assert exclusion("SOCIO " + "A" * 200) == "private"


def test_preview_needs_a_provider_and_a_current_permission(ctx, monkeypatch):
    app, client, ids = ctx
    doubt(app, ids["a"], "QX UNKNOWN")
    assert client.post(PATH).status_code == 401
    assert client.post(PATH, headers=auth(uuid.uuid4())).status_code == 403
    assert texts(view(client, ids["a"])) == ["QX UNKNOWN"]
    with app.state.sessions.begin() as s:
        s.get(AISettings, ids["a"]).notice_version -= 1
    assert client.post(PATH, headers=auth(ids["a"])).status_code == 409
    app.state.ai_config = None
    assert client.post(PATH, headers=auth(ids["b"])).status_code == 409


def test_shows_only_allowed_texts_and_says_what_stays(ctx):
    app, client, ids = ctx
    long = "B" * 121
    doubt(app, ids["a"], "QX  UNKNOWN ", "SOCIO PRUEBA", long)
    shown = view(client, ids["a"])
    assert set(shown) == {"items", "products", "excluded", "waiting", "fingerprint"}
    assert texts(shown) == ["QX UNKNOWN"]
    assert shown["excluded"] == [{"text": "SOCIO PRUEBA", "reason": "private"}, {"text": long, "reason": "too_long"}]
    assert set(shown["items"][0]) == {"id", "text", "product_ids"}


def test_only_own_pending_unanswered_doubts_of_confirmed_receipts(ctx):
    app, client, ids = ctx
    doubt(app, ids["b"], "OF ANOTHER FAMILY")
    doubt(app, ids["a"], "NOT CONFIRMED", status="pending_review")
    doubt(app, ids["a"], "ALREADY SOLVED", review="resolved")
    doubt(app, ids["a"], "ALREADY ASKED", proposal={"unknown": True})
    doubt(app, ids["a"], "Qx New", shop=ids["shop"])
    doubt(app, ids["a"], "QX NEW", shop=ids["other"])
    assert texts(view(client, ids["a"])) == ["Qx New"]


def test_forty_one_doubts_leave_one_waiting(ctx):
    app, client, ids = ctx
    doubt(app, ids["a"], "TITULAR PRUEBA", *(f"QX {chr(65 + n // 26)}{chr(65 + n % 26)}" for n in range(41)))
    shown = view(client, ids["a"])
    assert (len(shown["items"]), shown["waiting"], len(shown["excluded"])) == (40, 1, 1)
    assert texts(shown)[0] == "QX AA" and "QX BO" not in texts(shown)


def test_candidate_learned_in_another_store_shows_only_the_product_name(ctx):
    app, client, ids = ctx
    learned = product(app, "Pasta corta", ids["a"], "MACARRONS RATLLATS", ids["a"], ids["other"])
    doubt(app, ids["a"], "MACARRONS RATLL.", shop=ids["shop"])
    shown = view(client, ids["a"])
    assert shown["products"] == [{"id": str(learned), "name": "Pasta corta"}]
    assert shown["items"][0]["product_ids"] == [str(learned)]
    assert "RATLLATS" not in json.dumps(shown) and "Other shop" not in json.dumps(shown)


def test_foreign_private_unlike_and_filtered_products_are_not_candidates(ctx):
    app, client, ids = ctx
    product(app, "Leche entera", ids["b"])
    shared = product(app, "Leche desnatada")
    product(app, "Bebida B", None, "LECHE ENTERA B", ids["b"])
    product(app, "Leche del socio", ids["a"])
    product(app, "Leche " + "x" * 120, ids["a"])
    product(app, "Tornillos", ids["a"])
    doubt(app, ids["a"], "LECHE ENTERA")
    shown = view(client, ids["a"])
    assert shown["products"] == [{"id": str(shared), "name": "Leche desnatada"}]


def test_at_most_eight_candidates_best_first(ctx):
    app, client, ids = ctx
    best = product(app, "Galleta avena", ids["a"])
    for n in range(12):
        product(app, f"Galleta {'abcdefghijkl'[n] * 5}", ids["a"])
    doubt(app, ids["a"], "GALLETA AVENA", "ZZZZ")
    shown = view(client, ids["a"])
    first, second = shown["items"]
    assert len(first["product_ids"]) == 8 and first["product_ids"][0] == str(best)
    assert second["product_ids"] == []
    assert len(shown["products"]) == 8


def test_preview_is_repeatable_and_writes_nothing(ctx, caplog):
    app, client, ids = ctx
    product(app, "Leche entera")
    doubt(app, ids["a"], "LECHE ENT", "SOCIO PRUEBA")

    def rows():
        with app.state.sessions() as s:
            return {t.name: s.execute(select(t)).all() for t in Base.metadata.sorted_tables}
    before = rows()
    with caplog.at_level("DEBUG"):
        first = view(client, ids["a"])
    assert view(client, ids["a"]) == first
    assert rows() == before and not before[AICall.__tablename__] and not before[AIBudget.__tablename__]
    assert "LECHE" not in caplog.text and "SOCIO" not in caplog.text


def test_approved_content_is_exactly_what_was_shown(ctx):
    app, client, ids = ctx
    product(app, "Leche entera")
    product(app, "Pan blanco")
    doubt(app, ids["a"], "LECHE ENT", "PAN BLANC", "QX UNKNOWN")
    shown = view(client, ids["a"])
    everything = approve(app, ids["a"], shown)
    assert [(i.text, i.names) for i in everything] == [
        ("LECHE ENT", ("Leche entera",)), ("PAN BLANC", ("Pan blanco",)), ("QX UNKNOWN", ())]
    by_text = {i["text"]: uuid.UUID(i["id"]) for i in shown["items"]}
    by_name = {p["name"]: uuid.UUID(p["id"]) for p in shown["products"]}
    fewer = approve(app, ids["a"], shown, removed_items={by_text["PAN BLANC"]}, removed_products={by_name["Leche entera"]})
    assert [(i.text, i.names) for i in fewer] == [("LECHE ENT", ()), ("QX UNKNOWN", ())]
    assert approve(app, ids["a"], shown, removed_items=set(by_text.values())) == []


@pytest.mark.parametrize("change", ["new doubt", "answered", "renamed", "new candidate"])
def test_any_change_after_showing_invalidates_the_approval(ctx, change):
    app, client, ids = ctx
    known = product(app, "Leche entera")
    doubt(app, ids["a"], "LECHE ENT", "QX UNKNOWN")
    shown = view(client, ids["a"])
    if change == "new doubt":
        doubt(app, ids["a"], "ANOTHER LINE")
    elif change == "new candidate":
        product(app, "Leche en polvo")
    else:
        with app.state.sessions.begin() as s:
            if change == "renamed":
                s.get(Product, known).canonical_name = "Leche de Prueba"
            else:
                s.scalars(select(NormalizationReview)).first().status = "resolved"
    with pytest.raises(ai_preview.PreviewChanged):
        approve(app, ids["a"], shown)


def test_approval_rejects_unknown_removals_and_other_families(ctx):
    app, client, ids = ctx
    doubt(app, ids["a"], "QX UNKNOWN")
    doubt(app, ids["b"], "ZW UNKNOWN")
    shown = view(client, ids["a"])
    # Ignoring an unknown removal could approve something the family believed removed.
    for removed in ({"removed_items": {uuid.uuid4()}}, {"removed_products": {uuid.uuid4()}}):
        with pytest.raises(ai_preview.PreviewChanged):
            approve(app, ids["a"], shown, **removed)
    with pytest.raises(ai_preview.PreviewChanged):
        approve(app, ids["b"], shown)


def test_no_route_can_send(ctx):
    app, _, _ = ctx
    paths = {path for path in app.openapi()["paths"] if "suggestions" in path}
    assert paths == {PATH}
