# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/bus_support.py
# Responsibility:   Implements bus_support.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Narzędzia testów szyny: publikacja przez outbox i oczekiwanie na warunek."""

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any

from nexus_events.outbox import Outbox
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


def session_factory(database_url: str) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(create_async_engine(database_url), expire_on_commit=False)


async def publish_to_outbox(
    sessions: async_sessionmaker[AsyncSession],
    envelopes: list[dict[str, Any]],
    environment: str = "produkcja",
) -> None:
    outbox = Outbox(environment)
    async with sessions() as session, session.begin():
        for envelope in envelopes:
            await outbox.add(session, envelope)


async def wait_for(
    condition: Callable[[], Awaitable[bool]], timeout: float = 10.0, interval: float = 0.05
) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if await condition():
            return
        await asyncio.sleep(interval)
    raise AssertionError(f"warunek niespełniony w {timeout} s")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
