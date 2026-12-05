# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/monitoring.py
# Responsibility:   Implements monitoring.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odczyt stanu grup i strumieni do metryk i kontroli gotowości.

Konto składnika ma w ACL tylko `XPENDING` i `XINFO STREAM|GROUPS` (`MEMORY USAGE` jest poza
zestawem), dlatego opóźnienie liczy się z identyfikatorów wpisów, a brak uprawnienia do
rozmiaru strumienia pomija próbkę zamiast przerywać odczyt.
"""

import time
from typing import Any

from valkey.exceptions import ResponseError

from nexus_events.metrics import Metrics


def entry_age_seconds(entry_id: str, now: float) -> float:
    """Funkcja zwraca wiek wpisu obliczony z milisekund w jego identyfikatorze."""
    return max(now - int(str(entry_id).split("-", 1)[0]) / 1000, 0.0)


async def _group_row(valkey: Any, stream: str, group: str) -> dict[str, Any] | None:
    try:
        rows = await valkey.xinfo_groups(stream)
    except ResponseError:
        return None
    return next((row for row in rows if row["name"] == group), None)


async def _oldest_pending_id(valkey: Any, stream: str, group: str) -> str | None:
    summary = await valkey.xpending(stream, group)
    return summary["min"] if summary and summary.get("pending") else None


async def _undelivered_anchor(valkey: Any, stream: str, row: dict[str, Any]) -> str:
    """Ostatni dostarczony wpis albo, gdy grupa nic nie czytała, pierwszy wpis strumienia."""
    last = str(row["last-delivered-id"])
    if last != "0-0":
        return last
    first = (await valkey.xinfo_stream(stream)).get("first-entry")
    return str(first[0]) if first else last


async def stream_group_state(valkey: Any, stream: str, group: str, now: float) -> tuple[int, float]:
    """Funkcja zwraca liczbę wpisów niepotwierdzonych i wiek najstarszego z nich albo
    niedostarczonego."""
    row = await _group_row(valkey, stream, group)
    if row is None:
        return 0, 0.0
    pending = int(row["pending"])
    ages = []
    oldest = await _oldest_pending_id(valkey, stream, group) if pending else None
    if oldest:
        ages.append(entry_age_seconds(oldest, now))
    if int(row.get("lag") or 0) > 0:
        ages.append(entry_age_seconds(await _undelivered_anchor(valkey, stream, row), now))
    return pending, max(ages, default=0.0)


async def refresh_group_metrics(
    valkey: Any, metrics: Metrics, group: str, streams: tuple[str, ...]
) -> None:
    now = time.time()
    pending, lag = 0, 0.0
    for stream in streams:
        stream_pending, stream_lag = await stream_group_state(valkey, stream, group, now)
        pending += stream_pending
        lag = max(lag, stream_lag)
        await _record_stream_bytes(valkey, metrics, stream)
    metrics.set_pending(group, pending)
    metrics.set_lag(group, lag)


async def _record_stream_bytes(valkey: Any, metrics: Metrics, stream: str) -> None:
    try:
        size = await valkey.memory_usage(stream)
    except ResponseError:
        return
    if size is not None:
        metrics.set_stream_bytes(stream, int(size))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
