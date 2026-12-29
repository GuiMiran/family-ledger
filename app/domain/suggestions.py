# @spectra BR-021
"""What an AI provider receives and may answer. Codes are temporary and mean nothing outside one call."""
import json
import uuid
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.ai_privacy import MAX_LENGTH, clean, exclusion


class ProviderFailed(Exception):
    """No answer and no reported use. `pause` marks errors that would repeat until someone fixes them."""

    def __init__(self, pause: bool = False):
        super().__init__("AI provider failed")
        self.pause = pause


class InvalidAnswer(Exception):
    """The whole answer is discarded."""


@dataclass(frozen=True)
class Prepared:
    request: dict
    input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class Reply:
    """`answers` is untrusted, or None when the call ended without a usable answer."""
    answers: object
    input_tokens: int
    output_tokens: int


class SuggestionProvider(ABC):
    @abstractmethod
    def prepare(self, model: str, payload: str) -> Prepared:
        """Build the exact request and its maximum use without contacting anyone."""

    @abstractmethod
    def send(self, prepared: Prepared) -> Reply:
        """Make one attempt, or raise ProviderFailed."""


def encode(items: Sequence[tuple[str, Sequence[tuple[uuid.UUID, str]]]]) -> tuple[str, dict[str, dict[str, uuid.UUID]]]:
    """Return the outgoing text and, for each line code, the product codes it may answer."""
    products: dict[uuid.UUID, tuple[str, str]] = {}
    lines, codes = [], {}
    for number, (text, options) in enumerate(items, 1):
        own = {}
        for product_id, name in options:
            code, _ = products.setdefault(product_id, (f"P{len(products) + 1}", name))
            own[code] = product_id
        codes[f"L{number}"] = own
        lines.append({"line": f"L{number}", "text": text, "options": list(own)})
    listed = [{"code": code, "name": name} for code, name in products.values()]
    return json.dumps({"lines": lines, "products": listed}, ensure_ascii=False, separators=(",", ":")), codes


def _result(answer: dict, options: dict[str, uuid.UUID]) -> dict:
    product, name = answer["product"], answer["new_name"]
    if product is not None:
        if name is not None or not isinstance(product, str) or product not in options:
            raise InvalidAnswer()
        return {"product_id": str(options[product])}
    if name is None:
        return {"unknown": True}
    if not isinstance(name, str):
        raise InvalidAnswer()
    name = clean(name)
    if not name or len(name) > MAX_LENGTH or not name.isprintable():
        raise InvalidAnswer()
    return {"new_name": name} if exclusion(name) is None else {"unknown": True}


def decode(answers: object, codes: dict[str, dict[str, uuid.UUID]]) -> list[dict]:
    """Return one result for each line, in order. Anything unexpected rejects the whole answer."""
    if not isinstance(answers, dict) or set(answers) != {"answers"} or not isinstance(answers["answers"], list):
        raise InvalidAnswer()
    results: dict[str, dict] = {}
    for answer in answers["answers"]:
        if not isinstance(answer, dict) or set(answer) != {"line", "product", "new_name"}:
            raise InvalidAnswer()
        line = answer["line"]
        if not isinstance(line, str) or line not in codes or line in results:
            raise InvalidAnswer()
        results[line] = _result(answer, codes[line])
    return [results.get(line, {"unknown": True}) for line in codes]
