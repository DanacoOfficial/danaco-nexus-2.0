# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/envelope.py
# Responsibility:   Implements envelope.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Budowa koperty zdarzenia z kontrolą rejestru typów i schematów kontraktu."""

import json
from collections.abc import Mapping
from functools import cache
from typing import Any

from jsonschema import Draft202012Validator
from nexus_api_contracts.contracts_data import load_json
from nexus_api_contracts.events import build_envelope

from nexus_events.registry import EventRegistry, default_registry

MAX_ENVELOPE_BYTES = 8 * 1024
ENVELOPE_SCHEMA_FILE = "events/envelope.schema.json"


class InvalidEnvelopeError(ValueError):
    """Koperta odczytana ze strumienia nie spełnia schematu koperty."""


def build_event(
    event_type: str,
    *,
    source: str,
    subject: str | None,
    data: Mapping[str, Any],
    request_id: str | None = None,
    data_version: int | None = None,
    registry: EventRegistry | None = None,
) -> dict[str, Any]:
    """Funkcja buduje kopertę typu z rejestru; wersja `data` jest domyślnie bieżącą wersją z
    rejestru."""
    registry = registry or default_registry()
    entry = registry.check_publication(event_type, source)
    if entry.object_id_required and "object_id" not in data:
        raise ValueError(f"typ {event_type} wymaga data.object_id")
    envelope = build_envelope(
        event_type=event_type,
        source=source,
        subject=subject,
        data=data,
        request_id=request_id,
        data_version=data_version or entry.data_version,
    )
    if len(encode_envelope(envelope)) > MAX_ENVELOPE_BYTES:
        raise ValueError(f"koperta {event_type} przekracza {MAX_ENVELOPE_BYTES} bajtów")
    return envelope


def encode_envelope(envelope: Mapping[str, Any]) -> bytes:
    return json.dumps(envelope, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


@cache
def _envelope_validator() -> Draft202012Validator:
    return Draft202012Validator(load_json(ENVELOPE_SCHEMA_FILE))


def parse_envelope(raw: str | bytes) -> dict[str, Any]:
    """Koperta ze strumienia; pełny schemat `data` sprawdził wydawca, tu sama koperta."""
    try:
        envelope = json.loads(raw)
    except json.JSONDecodeError as error:
        raise InvalidEnvelopeError(f"koperta nie jest poprawnym JSON: {error.msg}") from error
    errors = [e.message for e in _envelope_validator().iter_errors(envelope)]
    if errors:
        raise InvalidEnvelopeError("; ".join(errors))
    return envelope

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
