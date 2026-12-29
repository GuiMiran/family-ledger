# @spectra BR-019
"""Decide whether a text may leave for the AI. When in doubt it stays, whole.

It cannot recognize people's names: the family's own reading of the preview is the other half.
"""
import re
import unicodedata

MAX_LENGTH = 120

_WORDS = (
    "client", "cliente", "clienta", "clientes", "clientas", "socio", "socia", "socios", "socias", "titular", "titulares",
    "tarjeta", "tarjetas", "targeta", "targetes", "tarj", "visa", "mastercard", "factura", "facturas", "fact", "fra",
    "direccion", "adreca", "domicilio", "domicili", "calle", "carrer", "avda", "avenida", "avinguda",
    "telefono", "telefon", "tel", "tlf", "tfno", "movil", "mobil", "email", "correo", "correu",
    "nif", "dni", "nie", "cif", "iban", "pasaporte", "passaport", "matricula", "nombre", "apellido", "apellidos",
    "eur", "euro", "euros",
)
# Provinces of the old number plates.
_PROVINCES = ("a|ab|al|av|b|ba|bi|bu|c|ca|cc|ce|co|cr|cs|cu|gc|ge|gi|gr|gu|h|hu|ib|j|l|le|lo|lu|m|ma|me|ml|mu|na|o|or|ou|"
              "p|pm|po|s|sa|se|sg|so|ss|st|t|te|tf|to|v|va|vi|z|za")
_PRIVATE = re.compile("|".join((
    r"[@€]",
    r"https?:|www\.|[a-z0-9-]{2,}\.(?:com|es|cat|org|net|eu|info|io|app|gal|eus|test)\b",
    # Five digits with nothing but separators between them: phones, documents, cards and dates.
    r"(?:\d[^a-z0-9]*){5}",
    r"(?<!\d)\d{4}[ -]?[bcdfghjklmnprstvwxyz]{3}(?![a-z])",
    rf"\b(?:{_PROVINCES})[ -]?\d{{4}}[ -]?[a-z]{{1,2}}\b",
    r"\b[a-z]{2}\d{2}(?:[ -]?[a-z0-9]{4}){3}",
    rf"(?<![a-z])(?:{'|'.join(_WORDS)})(?![a-z])",
)))


def clean(text: str) -> str:
    """The one form that is both shown and approved."""
    return " ".join(unicodedata.normalize("NFC", text).split())


def exclusion(text: str) -> str | None:
    """Return why the text must stay, or None if it may leave after the family sees it."""
    # Compatibility forms and accents must not hide a digit or a word.
    plain = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).casefold()
    if not text.isprintable() or _PRIVATE.search(plain):
        return "private"
    return "too_long" if len(text) > MAX_LENGTH else None
