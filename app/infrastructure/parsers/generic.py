# @spectra BR-013
"""Best-effort reading for a receipt draft. Nothing here is confirmed: a person reviews every line."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from app.domain.receipts.models import ParsedLine, ParsedReceipt
from app.infrastructure.parsers.base import normalize_ocr_text

_AMOUNT = r"\d{1,4}[.,]\d{2}"
_TOTAL_RE = re.compile(rf"^\W*(?:IMPORTE\s+)?TOTAL\b[^\d]*(?P<t>{_AMOUNT})\s*(?:€|EUR)?\W*$", re.IGNORECASE)
_DATE_RE = re.compile(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4}|\d{2})\b")
_ITEM_RE = re.compile(rf"^(?:(?P<qty>[1-9]\d?)\s*[xX]?\s+)?(?P<desc>.*?[^\W\d_]{{2,}}.*?)\s+(?P<minus>-\s*)?(?P<t>{_AMOUNT})\s*(?P<after>-)?\s*(?:€|EUR)?\s*[A-Z*]?$")
_NOT_A_PRODUCT = re.compile(
    r"\b(?:SUBTOTAL|TOTAL|IVA|I\.V\.A|BASE|CUOTA|TARJETA|EFECTIVO|CAMBIO|ENTREGADO|ENTREGA|VISA|MASTERCARD|"
    r"MAESTRO|DEBIT|DEBITO|CREDITO|TEL|TELEFONO|TELÉFONO|NIF|CIF|FACTURA|AHORRO|PUNTOS|SALDO)\b", re.IGNORECASE)
_STORES = {"carrefour": "CARREFOUR", "condis": "CONDIS"}
_WEIGHT_OR_DISCOUNT = re.compile(r"\bkg\b|€/|EUR/|-\s*\d+[.,]\d{2}", re.IGNORECASE)
_PRICE_LEFTOVER = re.compile(r"^[\d.,:;()€—–\-]+$")


def _amount(value: str) -> Decimal:
    return Decimal(value.replace(",", "."))


def _date(text: str) -> date | None:
    for day, month, year in _DATE_RE.findall(text):
        try:
            return date(int(year) + (2000 if len(year) == 2 else 0), int(month), int(day))
        except ValueError:
            continue
    return None


def read_unknown_store(ocr_text: str) -> ParsedReceipt:
    """Lines shaped as text and amount, up to the total, for a store without its own format."""
    upper = ocr_text.upper()
    receipt = ParsedReceipt(supermarket_key=next((k for k, name in _STORES.items() if name in upper), "unknown"),
                            purchase_date=_date(ocr_text))
    for raw in normalize_ocr_text(ocr_text):
        text = raw.strip()
        if found := _TOTAL_RE.match(text):
            receipt.total_amount = _amount(found["t"])
            break
        if _NOT_A_PRODUCT.search(text) or not (found := _ITEM_RE.match(text)):
            continue
        if found["minus"] or found["after"]:
            receipt.discount_lines_total += _amount(found["t"])
            continue
        quantity, total = Decimal(found["qty"] or 1), _amount(found["t"])
        receipt.lines.append(ParsedLine(
            line_number=len(receipt.lines) + 1, raw_text=text, description=found["desc"].strip(), quantity=quantity,
            unit_price=(total / quantity).quantize(Decimal("0.0001")), line_total=total, confidence=0.5))
    receipt.total_discounts = receipt.discount_lines_total
    receipt.overall_confidence = 0.3 if receipt.lines else 0.0
    return receipt


def unread_lines(ocr_text: str, receipt: ParsedReceipt) -> list[dict]:
    """Printed lines that look like products but whose amount could not be read. The amount stays unknown."""
    if receipt.supermarket_key == "makro":
        return []
    lines = [raw.strip() for raw in normalize_ocr_text(ocr_text)]
    read = [line.raw_text.strip() for line in receipt.lines]
    # Addresses and headings come before the products.
    start = next((i for i, text in enumerate(lines) if text in read or text.upper() == "EUR"
                  or text.upper().startswith("DESCRIPCI")), None)
    if start is None:
        # Nothing readable: only the printed date separates an unknown heading from its products.
        start = next((i + 1 for i, text in enumerate(lines) if _date(text)), len(lines))
    found = []
    for text in lines[start:]:
        if text.upper().startswith("TOTAL"):
            break
        if text in read:
            read.remove(text)
            continue
        if _NOT_A_PRODUCT.search(text) or _WEIGHT_OR_DISCOUNT.search(text) or text.upper().startswith("DESCRIPCI"):
            continue
        counted = re.match(r"^([1-9]\d?)\s+(\D.*)$", text)
        if receipt.supermarket_key == "mercadona" and not counted:
            continue
        words = (counted[2] if counted else text).split()
        if len(words) > 1 and (any(c.isdigit() for c in words[-1]) or len(words[-1]) <= 3):
            words.pop()
        elif receipt.supermarket_key != "mercadona":
            continue  # Without a sign of an amount it may be any other printed text.
        price = next((i for i, word in enumerate(words) if i and re.fullmatch(_AMOUNT, word)), len(words))
        words = words[:price]
        while len(words) > 1 and _PRICE_LEFTOVER.match(words[-1]):
            words.pop()
        description = " ".join(words).rstrip(" —–-.,:;(")
        if re.search(r"[^\W\d_]{2,}", description):
            found.append({"description": description[:200], "quantity": counted[1] if counted else "1"})
    return found[:100]
