"""Walidacja deklaracji `extensions/premium.json` według schematu zał. A.8."""

import json
from collections.abc import Callable
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from nexus_app_contract.schemas import load_schema

SCHEMA_PATH = "rozszerzenia/premium-extensions.schema.json"
SPECIFICATION = "architektura-nexus.md zał. A.8"


@cache
def _validator() -> Draft202012Validator:
    return Draft202012Validator(load_schema(SCHEMA_PATH))


def _location(error: ValidationError) -> str:
    parts = ""
    for element in error.absolute_path:
        parts += f"[{element}]" if isinstance(element, int) else f".{element}"
    return parts.lstrip(".") or "deklaracja"


def _additional_properties(error: ValidationError) -> str:
    known = set(error.schema.get("properties", {}))
    unknown = sorted(set(error.instance) - known)
    return f"pole spoza schematu: {', '.join(unknown)}"


def _required(error: ValidationError) -> str:
    missing = [name for name in error.validator_value if name not in error.instance]
    return f"brak wymaganego pola: {', '.join(missing)}"


def _enum(error: ValidationError) -> str:
    allowed = ", ".join(str(value) for value in error.validator_value)
    return f"niedozwolona wartość {error.instance!r}; dozwolone: {allowed}"


def _const(error: ValidationError) -> str:
    return f"wartość musi być równa {error.validator_value!r}, jest {error.instance!r}"


def _pattern(error: ValidationError) -> str:
    return f"wartość {error.instance!r} nie pasuje do wzorca {error.validator_value}"


def _type(error: ValidationError) -> str:
    return f"niewłaściwy typ wartości {error.instance!r}; oczekiwany: {error.validator_value}"


def _min_items(error: ValidationError) -> str:
    return f"lista musi mieć co najmniej {error.validator_value} element(y)"


def _unique_items(error: ValidationError) -> str:
    return "elementy listy muszą być unikalne"


def _contains(error: ValidationError) -> str:
    return "lista nie zawiera wymaganego elementu (zakresy punktu muszą obejmować nexus.agent)"


_DESCRIBERS: dict[str, Callable[[ValidationError], str]] = {
    "additionalProperties": _additional_properties,
    "required": _required,
    "enum": _enum,
    "const": _const,
    "pattern": _pattern,
    "type": _type,
    "minItems": _min_items,
    "uniqueItems": _unique_items,
    "contains": _contains,
}


def describe(error: ValidationError) -> str:
    describer = _DESCRIBERS.get(str(error.validator))
    reason = describer(error) if describer else f"naruszona reguła {error.validator}"
    return f"{_location(error)}: {reason} ({SPECIFICATION})"


def validate_declaration(document: Any) -> list[str]:
    errors = sorted(_validator().iter_errors(document), key=lambda e: list(map(str, e.path)))
    return [describe(error) for error in errors]


def validate_declaration_file(path: Path) -> list[str]:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        return [f"nie można odczytać pliku: {exc.strerror} ({SPECIFICATION})"]
    except json.JSONDecodeError as exc:
        return [f"niepoprawny JSON: {exc.msg}, wiersz {exc.lineno} ({SPECIFICATION})"]
    return validate_declaration(document)
