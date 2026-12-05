# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/problems.py
# Responsibility:   Implements problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Błędy RFC 9457 `application/problem+json` według katalogu `contracts/problems.json`."""

from collections.abc import Mapping
from functools import lru_cache
from typing import Any

from nexus_api_contracts.contracts_data import load_json

MEDIA_TYPE = "application/problem+json"
COMMON_FIELDS = ("type", "title", "status", "detail", "instance", "request_id")


class UnknownProblemType(ValueError):
    pass


@lru_cache(maxsize=1)
def problem_catalog() -> dict[str, dict[str, Any]]:
    return {entry["type"]: entry for entry in load_json("problems.json")["types"]}


def type_url(code: str) -> str:
    return load_json("problems.json")["type_base_url"] + code


def _check_extensions(
    entry: Mapping[str, Any], extensions: Mapping[str, Any], internal: bool
) -> None:
    spec = entry["extensions"]
    for name, value in extensions.items():
        if name not in spec or (spec[name].get("internal_only") and not internal):
            raise ValueError(f"rozszerzenie {name!r} niedozwolone dla typu {entry['type']!r}")
        allowed = spec[name].get("enum")
        if allowed is not None and value not in allowed:
            raise ValueError(f"wartość {value!r} pola {name!r} spoza {allowed}")
    missing = [
        name for name, item in spec.items() if item.get("required") and name not in extensions
    ]
    if missing:
        raise ValueError(f"brak wymaganych rozszerzeń typu {entry['type']!r}: {missing}")


class ProblemError(Exception):
    """Błąd domenowy mapowany na problem+json; `instance` i `request_id` dodaje warstwa HTTP."""

    def __init__(self, code: str, detail: str, *, internal: bool = False, **extensions: Any):
        entry = problem_catalog().get(code)
        if entry is None:
            raise UnknownProblemType(code)
        _check_extensions(entry, extensions, internal)
        super().__init__(detail)
        self.code = code
        self.status: int = entry["status"]
        self.detail = detail
        self.extensions = dict(extensions)

    def document(self, *, instance: str, request_id: str | None) -> dict[str, Any]:
        entry = problem_catalog()[self.code]
        return {
            "type": type_url(self.code),
            "title": entry["title"],
            "status": self.status,
            "detail": self.detail,
            "instance": instance,
            "request_id": request_id,
            **self.extensions,
        }

    def headers(self) -> dict[str, str]:
        headers = {"Content-Type": MEDIA_TYPE}
        delay = self.extensions.get("retry_after_seconds")
        if delay is not None:
            headers["Retry-After"] = str(delay)
        return headers


def internal_error() -> ProblemError:
    """Odpowiedź 500 bez treści wyjątku; pełny wyjątek trafia wyłącznie do dziennika z `request_id`."""
    return ProblemError(
        "internal-error", "Coś poszło nie tak po naszej stronie. Spróbuj ponownie za chwilę."
    )


def check_document(document: Mapping[str, Any]) -> list[str]:
    """Zwraca naruszenia kontraktu problem+json (pusta lista, gdy dokument jest poprawny)."""
    issues = [f"brak pola {field}" for field in COMMON_FIELDS if field not in document]
    url = str(document.get("type", ""))
    code = url.removeprefix(load_json("problems.json")["type_base_url"])
    entry = problem_catalog().get(code)
    if entry is None or code == url:
        return [*issues, f"typ spoza katalogu: {url}"]
    if document.get("status") != entry["status"]:
        issues.append(f"status {document.get('status')} zamiast {entry['status']}")
    if document.get("title") != entry["title"]:
        issues.append("title różni się od katalogu")
    if not document.get("request_id"):
        issues.append("pusty request_id")
    return issues

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
