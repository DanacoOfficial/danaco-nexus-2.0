# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/extensions.py
# Responsibility:   Implements extensions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Walidacja deklaracji `extensions/premium.json` według schematu (overview.md, załącznik „Punkty rozszerzeń Premium”)."""

import json
from collections.abc import Callable
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from nexus_app_contract.schemas import load_schema

SCHEMA_PATH = "extensions/premium-extensions.schema.json"
REGISTRATION_SCHEMA_PATH = "extensions/extensions.schema.json"
SPECIFICATION = "overview.md zał. A.8"


@cache
def _validator(schema_path: str = SCHEMA_PATH) -> Draft202012Validator:
    return Draft202012Validator(load_schema(schema_path))


def _location(error: ValidationError, root: str = "deklaracja") -> str:
    parts = ""
    for element in error.absolute_path:
        parts += f"[{element}]" if isinstance(element, int) else f".{element}"
    return parts.lstrip(".") or root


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


def describe(error: ValidationError, root: str = "deklaracja") -> str:
    describer = _DESCRIBERS.get(str(error.validator))
    reason = describer(error) if describer else f"naruszona reguła {error.validator}"
    return f"{_location(error, root)}: {reason} ({SPECIFICATION})"


def _validate(document: Any, schema_path: str, root: str) -> list[str]:
    validator = _validator(schema_path)
    errors = sorted(validator.iter_errors(document), key=lambda e: list(map(str, e.path)))
    return [describe(error, root) for error in errors]


def validate_declaration(document: Any) -> list[str]:
    return _validate(document, SCHEMA_PATH, "deklaracja")


def validate_registration(document: Any) -> list[str]:
    return _validate(document, REGISTRATION_SCHEMA_PATH, "rejestracja")


def read_json_document(path: Path) -> tuple[Any, list[str]]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), []
    except OSError as exc:
        return None, [f"nie można odczytać pliku: {exc.strerror} ({SPECIFICATION})"]
    except json.JSONDecodeError as exc:
        return None, [f"niepoprawny JSON: {exc.msg}, wiersz {exc.lineno} ({SPECIFICATION})"]


def validate_declaration_file(path: Path) -> list[str]:
    document, errors = read_json_document(path)
    return errors or validate_declaration(document)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
