# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/events.py
# Responsibility:   Implements events.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Koperta zdarzeń (overview.md, załącznik „Koperta zdarzeń i publikacja”): budowa, walidacja
schematami z `contracts/events/` i pola zakazane."""

import json
import os
import re
import time
import uuid
from collections.abc import Iterator, Mapping
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from nexus_api_contracts.contracts_data import contracts_dir, load_json

_SCHEMA_FILE = re.compile(r"^(?P<type>[a-z][a-z0-9_.]*)\.v(?P<version>\d+)\.json$")
ENVELOPE_SCHEMA = "envelope.schema.json"
FORBIDDEN_FIELDS_FILE = "events/forbidden-fields.json"


def load_json_file(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


class EnvelopeError(ValueError):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def uuid7(*, unix_ms: int | None = None, random_bytes: bytes | None = None) -> str:
    """Funkcja zwraca UUIDv7 (RFC 9562): 48 bitów czasu w ms, wersja 7, wariant 10, reszta
    losowa."""
    milliseconds = unix_ms if unix_ms is not None else time.time_ns() // 1_000_000
    randomness = random_bytes if random_bytes is not None else os.urandom(10)
    value = (milliseconds & (2**48 - 1)) << 80
    value |= 0x7 << 76
    value |= (int.from_bytes(randomness[:2], "big") & 0x0FFF) << 64
    value |= 0b10 << 62
    value |= int.from_bytes(randomness[2:10], "big") & (2**62 - 1)
    return str(uuid.UUID(int=value))


def _walk_keys(node: Any, prefix: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(node, Mapping):
        for key, value in node.items():
            yield f"{prefix}/{key}", key
            yield from _walk_keys(value, f"{prefix}/{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _walk_keys(value, f"{prefix}/{index}")


def _exception_applies(exception: Mapping[str, Any], event_type: str) -> bool:
    return any(
        event_type == pattern or (pattern.endswith("*") and event_type.startswith(pattern[:-1]))
        for pattern in exception["types"]
    )


def find_forbidden_fields(event_type: str, data: Any) -> list[str]:
    """Funkcja zwraca ścieżki pól `data` o nazwach z `forbidden-fields.json` (z wyjątkami per
    typ)."""
    rules = load_json(FORBIDDEN_FIELDS_FILE)
    allowed = {e["field"] for e in rules["exceptions"] if _exception_applies(e, event_type)}
    forbidden = set(rules["fields"]) - allowed
    return [path for path, name in _walk_keys(data) if name in forbidden]


def _pointer(error: Any) -> str:
    return "/" + "/".join(str(part) for part in error.absolute_path)


class EventCatalog:
    """Zbiór schematów `<typ>.v<n>.json` z katalogu; waliduje całe koperty."""

    def __init__(self, directory: Path):
        self._schemas: dict[tuple[str, int], dict[str, Any]] = {}
        registry = Registry()
        for path in sorted(directory.glob("*.json")):
            document = load_json_file(path)
            if "$id" in document:
                registry = registry.with_resource(document["$id"], Resource.from_contents(document))
            match = _SCHEMA_FILE.match(path.name)
            if match:
                self._schemas[(match["type"], int(match["version"]))] = document
        self._registry = registry
        self._envelope = load_json_file(directory / ENVELOPE_SCHEMA)

    def types(self) -> frozenset[str]:
        return frozenset(event_type for event_type, _ in self._schemas)

    def validate(self, envelope: Mapping[str, Any]) -> None:
        errors = self._errors(envelope)
        if errors:
            raise EnvelopeError(errors)

    def _errors(self, envelope: Mapping[str, Any]) -> list[str]:
        base = Draft202012Validator(self._envelope, registry=self._registry)
        found = [f"{_pointer(e)}: {e.message}" for e in base.iter_errors(envelope)]
        if found:
            return found
        key = (envelope["type"], envelope["data_version"])
        schema = self._schemas.get(key)
        if schema is None:
            return [f"nieznany typ albo wersja zdarzenia: {key[0]} v{key[1]}"]
        found = [
            f"{_pointer(e)}: {e.message}"
            for e in Draft202012Validator(schema, registry=self._registry).iter_errors(envelope)
        ]
        found += [
            f"/data{p}: pole zakazane" for p in find_forbidden_fields(key[0], envelope["data"])
        ]
        return found


@lru_cache(maxsize=1)
def default_catalog() -> EventCatalog:
    return EventCatalog(contracts_dir() / "events")


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def build_envelope(
    *,
    event_type: str,
    source: str,
    data: Mapping[str, Any],
    subject: str | None = None,
    request_id: str | None = None,
    data_version: int = 1,
    event_id: str | None = None,
    time_utc: str | None = None,
    catalog: EventCatalog | None = None,
) -> dict[str, Any]:
    envelope = {
        "id": event_id or uuid7(),
        "type": event_type,
        "source": source,
        "subject": subject,
        "time": time_utc or _now(),
        "data_version": data_version,
        "request_id": request_id,
        "data": dict(data),
    }
    (catalog or default_catalog()).validate(envelope)
    return envelope

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
