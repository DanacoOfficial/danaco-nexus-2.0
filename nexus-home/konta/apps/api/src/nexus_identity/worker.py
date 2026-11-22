# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Proces roboczy: bez portu HTTP; do zamknięcia na sygnał utrzymuje kontrole zależności."""

from __future__ import annotations

import asyncio
import logging

from .health import HealthRegistry
from .server import stop_on_signals

LOGGER = logging.getLogger(__name__)


async def work(health: HealthRegistry) -> None:
    stopped = asyncio.Event()
    stop_on_signals(stopped.set)
    await health.start()
    LOGGER.info("proces roboczy uruchomiony")
    try:
        await stopped.wait()
    finally:
        await health.stop()
        LOGGER.info("proces roboczy zatrzymany")
