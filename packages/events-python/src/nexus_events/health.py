# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/health.py
# Responsibility:   Implements health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wkład szyny do `/health/ready?rodzaj=ciezka`: łączność z Valkey, wiek outboksu, opóźnienie
grup."""

import time
from collections.abc import Sequence
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from nexus_events.consumer import Consumer
from nexus_events.monitoring import stream_group_state
from nexus_events.relay import oldest_pending_seconds

WARNING_SECONDS = 300.0
ERROR_SECONDS = 1800.0
RANK = {"ok": 0, "warning": 1, "error": 2}


def level_for(seconds: float) -> str:
    if seconds > ERROR_SECONDS:
        return "error"
    return "warning" if seconds > WARNING_SECONDS else "ok"


async def check_bus(
    valkey: Any,
    sessions: async_sessionmaker[AsyncSession] | None,
    consumers: Sequence[Consumer] = (),
) -> dict[str, Any]:
    """Funkcja zwraca stan szyny z poziomem `ok`, `warning` albo `error` (progi z `nexus-doctor`: 5
    i 30 minut)."""
    try:
        await valkey.ping()
    except Exception:  # noqa: BLE001 - każda awaria łączności to błąd gotowości
        return {"status": "error", "valkey": False}
    report: dict[str, Any] = {"status": "ok", "valkey": True}
    levels = ["ok"]
    if sessions is not None:
        async with sessions() as session:
            age = await oldest_pending_seconds(session)
        report["outbox_oldest_seconds"] = age
        levels.append(level_for(age))
    now = time.time()
    lags = {}
    for consumer in consumers:
        lag = max(
            [
                0.0,
                *[
                    (await stream_group_state(valkey, s, consumer.group, now))[1]
                    for s in consumer.streams
                ],
            ]
        )
        lags[consumer.group] = lag
        levels.append(level_for(lag))
    report["group_lag_seconds"] = lags
    report["status"] = max(levels, key=RANK.__getitem__)
    return report

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
