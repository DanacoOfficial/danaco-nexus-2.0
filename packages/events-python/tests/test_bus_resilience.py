# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_resilience.py
# Responsibility:   Implements test_bus_resilience.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Scenariusze awarii na prawdziwym Valkey i PostgreSQL (kryteria ukończenia biblioteki szyny zdarzeń w Pythonie)."""

import asyncio
import os
import signal
import sys
import time
from pathlib import Path

import bus_fixtures
import pytest
import sqlalchemy as sa
from bus_fixtures import ValkeyInstance
from bus_support import publish_to_outbox, session_factory, wait_for
from event_samples import FILE_GROUP, file_event
from nexus_events.connection import connect
from nexus_events.consumer import Consumer, ConsumerConfig
from nexus_events.relay import OutboxRelay
from nexus_events.tables import event_outbox, processed_events

database = bus_fixtures.database
postgres_cluster = bus_fixtures.postgres_cluster
valkey_instance = bus_fixtures.valkey_instance

STREAM = "nexus:events:cloud"
CLAIM_DEADLINE_SECONDS = 90
DRAIN_DEADLINE_SECONDS = 60
OUTAGE_SECONDS = int(os.environ.get("DANACO_NEXUS_2_EVENTS_TEST_OUTAGE_SECONDS", "70"))
TOTAL_EVENTS = 10_000


@pytest.mark.slow
async def test_zabity_konsument_traci_wpis_a_inny_go_przejmuje_w_90_sekund(
    database: str, valkey_instance: ValkeyInstance, tmp_path: Path
) -> None:
    sessions = session_factory(database)
    envelope = file_event()
    await publish_to_outbox(sessions, [envelope])
    relay = OutboxRelay(database, valkey_instance.settings())
    await relay.publish_pending()
    await relay.close()
    ready = tmp_path / "ready"
    child = await asyncio.create_subprocess_exec(
        sys.executable,
        str(Path(__file__).with_name("stalled_consumer.py")),
        database,
        valkey_instance.socket,
        str(ready),
    )
    try:
        deadline = time.monotonic() + 20
        while not ready.exists() and time.monotonic() < deadline:
            await asyncio.sleep(0.1)
        assert ready.read_text(encoding="utf-8") == envelope["id"]
    finally:
        child.send_signal(signal.SIGKILL)
        await child.wait()
    killed_at = time.monotonic()
    seen: list[str] = []

    async def handler(received, session) -> None:
        seen.append(received["id"])

    rescuer = Consumer(FILE_GROUP, handler, valkey_instance.settings(), session_factory=sessions)
    task = asyncio.create_task(rescuer.run())

    async def taken_over() -> bool:
        return bool(seen)

    try:
        await wait_for(taken_over, timeout=CLAIM_DEADLINE_SECONDS + 5, interval=0.5)
        assert time.monotonic() - killed_at <= CLAIM_DEADLINE_SECONDS
        pending = await rescuer._valkey.xpending(STREAM, FILE_GROUP)
        assert pending["pending"] == 0
    finally:
        rescuer.stop()
        await asyncio.wait_for(task, 10)
        await rescuer.close()


async def _count(sessions, table, column) -> int:
    async with sessions() as session:
        return await session.scalar(sa.select(sa.func.count(column)))


@pytest.mark.slow
async def test_restart_valkey_z_aof_nie_gubi_zadnego_z_10000_zdarzen(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    sessions = session_factory(database)
    ids = []
    for _ in range(TOTAL_EVENTS // 500):
        batch = [file_event() for _ in range(500)]
        ids.extend(e["id"] for e in batch)
        await publish_to_outbox(sessions, batch)
    relay = OutboxRelay(database, valkey_instance.settings())
    while await relay.publish_pending():
        pass
    await relay.close()
    handled: set[str] = set()

    async def handler(envelope, session) -> None:
        handled.add(envelope["id"])

    config = ConsumerConfig(block_ms=200, batch_size=500)
    consumer = Consumer(
        FILE_GROUP, handler, valkey_instance.settings(), session_factory=sessions, config=config
    )
    await consumer.ensure_groups()
    while len(handled) < TOTAL_EVENTS // 2:
        await consumer.read_once()
    await consumer.close()
    valkey_instance.restart()
    client = connect(valkey_instance.settings())
    assert await client.xlen(STREAM) == TOTAL_EVENTS
    await client.aclose()
    consumer = Consumer(
        FILE_GROUP, handler, valkey_instance.settings(), session_factory=sessions, config=config
    )
    while len(handled) < TOTAL_EVENTS:
        assert await consumer.read_once() > 0
    await consumer.close()
    assert handled == set(ids)
    assert await _count(sessions, processed_events, processed_events.c.event_id) == TOTAL_EVENTS


@pytest.mark.slow
async def test_przerwa_szyny_nie_gubi_zdarzen_a_outbox_oprozni_sie_w_60_sekund(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    sessions = session_factory(database)
    relay = OutboxRelay(database, valkey_instance.settings())
    valkey_instance.stop()
    task = asyncio.create_task(relay.run())
    total = 0
    started = time.monotonic()
    while time.monotonic() - started < OUTAGE_SECONDS:
        await publish_to_outbox(sessions, [file_event() for _ in range(20)])
        total += 20
        await asyncio.sleep(5)
    assert await _count(sessions, event_outbox, event_outbox.c.id) == total
    valkey_instance.start()
    restored_at = time.monotonic()

    async def drained() -> bool:
        async with sessions() as session:
            waiting = await session.scalar(
                sa.select(sa.func.count()).where(event_outbox.c.published_at.is_(None))
            )
        return waiting == 0

    try:
        await wait_for(drained, timeout=DRAIN_DEADLINE_SECONDS + 5, interval=0.5)
        assert time.monotonic() - restored_at <= DRAIN_DEADLINE_SECONDS
    finally:
        relay.stop()
        await asyncio.wait_for(task, 10)
        await relay.close()
    client = connect(valkey_instance.settings())
    assert await client.xlen(STREAM) == total
    await client.aclose()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
