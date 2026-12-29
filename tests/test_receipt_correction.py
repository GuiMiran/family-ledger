"""Drafts to correct, any-store reading, repeated receipts and deletion. Synthetic data only."""
import uuid

import pytest
from sqlalchemy import func, select

from app.domain.ocr import OCRResult
from app.infrastructure.db.orm import (Family, InventoryEntry, NormalizationReview, Product, ProductAlias,
    ProductPriceHistory, Receipt, ReceiptEvent, ReceiptLine, ReceiptSubmission)
from app.infrastructure.parsers.generic import read_unknown_store
from tests.test_capture import app_client, upload  # noqa: F401 - fixture
from tests.test_receipt_api import api, headers, purchase  # noqa: F401 - fixture

MERCADONA = """SYNTHETIC TEST DATA
MERCADONA
02/01/2030 10:15
Descripcion P. Unit Importe
1 OBJETO ALFA 2,00
3 OBJETO BETA — 1,10 330
1 OBJETO GAMMA 12U 265
TOTAL (€) 7,95
IVA BASE IMPONIBLE (€) CUOTA (€)
1 TEXTO POSTERIOR 99
"""


def draft(app_client, text):
    _, client, fake, auth = app_client
    fake.result = OCRResult(text)
    return upload(client, auth)


def test_misread_amounts_become_a_draft_with_what_is_missing(app_client):
    result = draft(app_client, MERCADONA)
    assert result.status_code == 200, result.text
    body = result.json()
    assert [line["description"] for line in body["parsed_receipt"]["lines"]] == ["OBJETO ALFA"]
    assert body["unread_lines"] == [{"description": "OBJETO BETA", "quantity": "3"},
                                    {"description": "OBJETO GAMMA 12U", "quantity": "1"}]
    pending = {f["field_path"]: f for f in body["parsed_receipt"]["pending_fields"]}
    assert pending["total_amount"]["detected_value"] == "7.95"
    assert body["warnings"]
    app = app_client[0]
    with app.state.sessions() as session:
        assert session.scalar(select(func.count()).select_from(Receipt)) == 0


def test_unreconciled_draft_cannot_be_saved_until_corrected(app_client):
    _, client, _, auth = app_client
    parsed = draft(app_client, MERCADONA).json()["parsed_receipt"]
    assert client.post("/api/v1/receipts", headers={**auth, "Idempotency-Key": "a"}, json=parsed).status_code == 422
    for number, (name, quantity, total) in enumerate([("OBJETO BETA", "3", "3.30"), ("OBJETO GAMMA", "1", "2.65")], 2):
        parsed["lines"].append({"line_number": number, "raw_text": name, "description": name,
                                "quantity": quantity, "line_total": total, "confidence": 1})
    parsed["pending_fields"] = []
    saved = client.post("/api/v1/receipts", headers={**auth, "Idempotency-Key": "b"}, json=parsed)
    assert saved.status_code == 201, saved.text
    assert saved.json()["status"] == "confirmed" and len(saved.json()["lines"]) == 3


def test_complete_receipt_has_nothing_unread(app_client):
    body = draft(app_client, "LIDL\nALFA 2,00 B\nBETA 1,00 A\n 0,500 kg x 2,00 EUR/kg\nTOTAL 3,00\n02/01/2030 12:34").json()
    assert body["unread_lines"] == [] and body["parsed_receipt"]["pending_fields"] == [] and body["warnings"] == []


def test_store_without_its_own_format_is_read_but_never_confirmed_alone(app_client):
    _, client, _, auth = app_client
    body = draft(app_client, "FRUTERIA SINTETICA\nCALLE INVENTADA 3\n02-01-30\n2 NARANJAS 3,20 €\nPLATANOS 1.80\n"
                 "DESCUENTO -0,50\nSUBTOTAL 5,00\nTOTAL A PAGAR 4,50\nTARJETA 4,50\n").json()
    parsed = body["parsed_receipt"]
    assert (parsed["supermarket_key"], parsed["purchase_date"], parsed["total_amount"]) == ("unknown", "2030-01-02", "4.50")
    assert [(line["description"], line["quantity"], line["line_total"]) for line in parsed["lines"]] == [
        ("NARANJAS", "2", "3.20"), ("PLATANOS", "1", "1.80")]
    assert parsed["discount_lines_total"] == "0.50"
    assert {f["field_path"] for f in parsed["pending_fields"]} == {"lines[0].line_total", "lines[1].line_total"}
    saved = client.post("/api/v1/receipts", headers={**auth, "Idempotency-Key": "a"}, json=parsed).json()
    assert saved["status"] == "pending_review"


def test_only_unread_products_still_give_a_draft(app_client):
    body = draft(app_client, "CARREFOUR\nCALLE INVENTADA 3\n26/12/2030 19:40\nLECHE SINTETICA 099\nTOTAL 0,99").json()
    assert body["parsed_receipt"]["supermarket_key"] == "carrefour" and body["parsed_receipt"]["lines"] == []
    assert body["unread_lines"] == [{"description": "LECHE SINTETICA", "quantity": "1"}]


@pytest.mark.parametrize("text,expected", [("31/02/2030 SHOP", None), ("99/99/9999\n03.04.2030", "2030-04-03")])
def test_impossible_dates_are_not_invented(text, expected):
    found = read_unknown_store(text).purchase_date
    assert (found.isoformat() if found else None) == expected


def test_parse_route_keeps_unknown_stores_empty(app_client):
    result = app_client[1].post("/api/v1/receipts/parse", json={"ocr_text": "FRUTERIA\nNARANJAS 3,20\nTOTAL 3,20"})
    assert result.json()["lines"] == []


def save(client, family, key="create-1", **changes):
    result = client.post("/api/v1/receipts", headers=headers(family, key), json={**purchase(), **changes})
    assert result.status_code == 201, result.text
    return result.json()["id"]


def repeated(client, family, day="2026-11-07", total="6.00"):
    return client.get("/api/v1/receipt-duplicates", headers=headers(family),
                      params={"purchase_date": day, "total_amount": total})


def test_repeated_receipt_is_announced_only_to_its_family_and_not_blocked(api):
    _, client, a, b = api
    assert repeated(client, a).json() == {"items": []}
    first = save(client, a)
    assert repeated(client, a).json() == {"items": [{"id": first, "status": "confirmed", "products": 2}]}
    assert repeated(client, a, total="6.01").json() == repeated(client, a, day="2026-11-08").json() == {"items": []}
    assert repeated(client, b).json() == {"items": []}
    save(client, a, "create-2")
    assert len(repeated(client, a).json()["items"]) == 2
    assert client.get("/api/v1/receipt-duplicates", params={"purchase_date": "2026-11-07", "total_amount": "6"}).status_code == 401
    assert repeated(client, uuid.uuid4()).status_code == 403
    assert repeated(client, a, total="-1").status_code == 422


def left(app, family=None):
    with app.state.sessions() as session:
        return {model.__name__: session.scalar(select(func.count()).select_from(model)) for model in (
            Receipt, ReceiptLine, ReceiptEvent, InventoryEntry, ReceiptSubmission, NormalizationReview, ProductPriceHistory)}


def test_delete_removes_everything_derived_and_keeps_the_rest(api):
    app, client, a, b = api
    first, second, other = save(client, a), save(client, a, "create-2"), save(client, b)
    doubt = client.get("/api/v1/product-reviews", headers=headers(a)).json()["items"][0]["id"]
    assert client.post(f"/api/v1/product-reviews/{doubt}/resolve", headers=headers(a),
                       json={"new_product": {"name": "Manzana sintética", "unit": "unit"}}).status_code == 200
    before = left(app)
    assert before["ProductPriceHistory"] == 2
    assert client.delete(f"/api/v1/receipts/{first}", headers=headers(a)).status_code == 204
    after = left(app)
    assert after == {"Receipt": 2, "ReceiptLine": 4, "ReceiptEvent": 2, "InventoryEntry": 4, "ReceiptSubmission": 2,
                     "NormalizationReview": 4, "ProductPriceHistory": 1}
    assert client.get("/api/v1/analytics", headers=headers(a)).json()["confirmed_total"] == "6.00"
    assert client.get("/api/v1/dashboard", headers=headers(a)).json()["confirmed_total"] == "6.00"
    assert [r["id"] for r in client.get("/api/v1/receipts", headers=headers(a)).json()] == [second]
    assert [r["id"] for r in client.get("/api/v1/receipts", headers=headers(b)).json()] == [other]
    with app.state.sessions() as session:
        assert session.scalar(select(func.count()).select_from(Product)) == 1
        assert session.scalar(select(func.count()).select_from(ProductAlias)) == 1
    assert client.delete(f"/api/v1/receipts/{first}", headers=headers(a)).status_code == 404


def test_delete_is_limited_to_the_family_and_needs_a_session(api):
    app, client, a, b = api
    receipt = save(client, a)
    before = left(app)
    assert client.delete(f"/api/v1/receipts/{receipt}", headers=headers(b)).status_code == 404
    assert client.delete(f"/api/v1/receipts/{receipt}").status_code == 401
    assert left(app) == before


def test_pending_receipt_can_be_deleted(api):
    app, client, a, _ = api
    receipt = save(client, a, purchase_date=None)
    assert client.delete(f"/api/v1/receipts/{receipt}", headers=headers(a)).status_code == 204
    assert set(left(app).values()) == {0}


def test_failed_delete_keeps_the_whole_receipt(api, monkeypatch):
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.orm import Session
    app, client, a, _ = api
    receipt = save(client, a)
    before = left(app)

    def fail(*args, **kwargs):
        raise OperationalError("synthetic", {}, Exception("synthetic"))
    monkeypatch.setattr(Session, "delete", fail)
    assert client.delete(f"/api/v1/receipts/{receipt}", headers=headers(a)).status_code == 503
    assert left(app) == before


def test_newest_receipts_come_first_when_asked(api):
    _, client, a, _ = api
    ids = [save(client, a, f"create-{n}") for n in range(3)]
    listed = client.get("/api/v1/receipts", headers=headers(a), params={"newest": True, "limit": 2}).json()
    assert [r["id"] for r in listed] == ids[:0:-1]
    assert [r["id"] for r in client.get("/api/v1/receipts", headers=headers(a)).json()] == ids
