# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/events.py
# Responsibility:   Implements events.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Dzienniki rejestru: zdarzenia `platform.release.*` w kopercie Nexusa i operacje potoku."""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

EVENTS_FILE = "events.jsonl"
OPERATIONS_FILE = "operations.jsonl"
EVENT_SOURCE = "nexus-platform/releases"
DATA_VERSION = 1
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def uuid7(moment_ms: int | None = None) -> str:
    """Funkcja zwraca UUIDv7 (RFC 9562): 48 bitów czasu w ms, wersja 7, wariant 10, reszta
    losowa."""
    moment_ms = int(time.time() * 1000) if moment_ms is None else moment_ms
    random = int.from_bytes(os.urandom(10))
    value = (moment_ms & (2**48 - 1)) << 80
    value |= 0x7 << 76
    value |= (random >> 68) << 64
    value |= 0b10 << 62
    value |= random & (2**62 - 1)
    text = f"{value:032x}"
    return f"{text[:8]}-{text[8:12]}-{text[12:16]}-{text[16:20]}-{text[20:]}"


def _append(file: Path, record: dict[str, Any]) -> None:
    """Jedna linia JSON jednym `write` w trybie dopisywania (plik ma `chattr +a`)."""
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
    descriptor = os.open(file, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o640)
    try:
        os.write(descriptor, line.encode())
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class ReleaseLog:
    """Zapis do `releases/log/`; katalog podaje wywołujący."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def event(self, event_type: str, data: dict[str, Any]) -> dict[str, Any]:
        envelope = {
            "id": uuid7(),
            "type": event_type,
            "source": EVENT_SOURCE,
            "subject": None,
            "time": datetime.now(UTC).strftime(TIME_FORMAT),
            "data_version": DATA_VERSION,
            "request_id": None,
            "data": data,
        }
        _append(self._directory / EVENTS_FILE, envelope)
        return envelope

    def operation(self, kind: str, **details: Any) -> None:
        record = {"time": datetime.now(UTC).strftime(TIME_FORMAT), "operation": kind, **details}
        _append(self._directory / OPERATIONS_FILE, record)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
