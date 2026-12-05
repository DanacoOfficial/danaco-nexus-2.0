# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/operator_commands.py
# Responsibility:   Implements operator_commands.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenia operatora szyny: `tail`, `pending`, `requeue`, `emit`."""

import json
import logging
import time
from collections.abc import AsyncIterator
from typing import Any

from nexus_events.config import EventBusSettings
from nexus_events.encoding import ENVELOPE_FIELD, encode_for_stream
from nexus_events.envelope import parse_envelope
from nexus_events.registry import (
    EventRegistry,
    RegistryViolationError,
    default_registry,
)
from nexus_events.streams import dead_stream_name, stream_name

AUDIT = logging.getLogger("nexus_events.audit")
PENDING_PAGE = 100
FOLLOW_BLOCK_MS = 5000


class OperatorError(RuntimeError):
    """Wyjątek oznacza polecenie operatora niemożliwe do wykonania w tym środowisku albo na tych
    danych."""


def _line(entry_id: str, fields: dict[str, str]) -> dict[str, Any]:
    return {"id": entry_id, **fields}


async def tail(
    valkey: Any, stream: str, count: int = 20, follow: bool = False
) -> AsyncIterator[dict[str, Any]]:
    """Funkcja zwraca ostatnie `count` wpisów (od najstarszego), a przy `follow` także nowe."""
    entries = list(reversed(await valkey.xrevrange(stream, count=count)))
    last = entries[-1][0] if entries else "0-0"
    for entry_id, fields in entries:
        yield _line(entry_id, fields)
    while follow:
        batches = await valkey.xread({stream: last}, block=FOLLOW_BLOCK_MS)
        for _, items in batches or []:
            for entry_id, fields in items:
                last = entry_id
                yield _line(entry_id, fields)


async def pending(valkey: Any, stream: str, group: str) -> dict[str, Any]:
    summary = await valkey.xpending(stream, group)
    rows = await valkey.xpending_range(stream, group, "-", "+", PENDING_PAGE)
    return {"stream": stream, "group": group, "summary": summary, "entries": rows}


async def requeue(
    valkey: Any, settings: EventBusSettings, group: str, entry_id: str | None = None
) -> list[str]:
    """Przenosi martwe wpisy grupy z powrotem do strumienia nadawcy; zwraca ich identyfikatory."""
    dead = dead_stream_name(settings.environment, group)
    if entry_id:
        entries = await valkey.xrange(dead, min=entry_id, max=entry_id)
    else:
        entries = await valkey.xrange(dead)
    moved = []
    registry = default_registry()
    for dead_id, fields in entries:
        envelope = parse_envelope(fields[ENVELOPE_FIELD])
        origin = stream_name(settings.environment, registry.event_type(envelope["type"]).owner)
        await valkey.xadd(origin, encode_for_stream(fields[ENVELOPE_FIELD]))
        await valkey.xdel(dead, dead_id)
        moved.append(dead_id)
        AUDIT.info(
            json.dumps(
                {
                    "action": "requeue",
                    "group": group,
                    "dead_entry": dead_id,
                    "event_id": envelope["id"],
                    "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            )
        )
    return moved


async def emit(
    valkey: Any, settings: EventBusSettings, raw: str, registry: EventRegistry | None = None
) -> str:
    """Wstrzykuje zdarzenie do strumienia właściciela typu; wyłącznie poza produkcją."""
    if settings.environment == "produkcja":
        raise OperatorError("emit jest dostępne tylko w instancji przedsionków (test, przedsionek)")
    envelope = parse_envelope(raw)
    registry = registry or default_registry()
    try:
        entry = registry.check_publication(envelope["type"], envelope["source"])
    except RegistryViolationError as error:
        raise OperatorError(str(error)) from error
    stream = stream_name(settings.environment, entry.owner)
    return await valkey.xadd(stream, encode_for_stream(raw))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
