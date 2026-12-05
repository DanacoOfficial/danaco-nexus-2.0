# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_outbox_relay.py
# Responsibility:   Implements test_bus_outbox_relay.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import asyncio
import time

import bus_fixtures
import pytest
import sqlalchemy as sa
from bus_fixtures import ValkeyInstance
from bus_support import publish_to_outbox, session_factory, wait_for
from event_samples import file_event
from nexus_events.connection import connect
from nexus_events.metrics import Metrics
from nexus_events.relay import (
    BACKOFF_MAX_SECONDS,
    OutboxRelay,
    listen_dsn,
    next_backoff,
    oldest_pending_seconds,
)
from nexus_events.tables import event_outbox
from valkey.exceptions import ConnectionError as ValkeyConnectionError

database = bus_fixtures.database
postgres_cluster = bus_fixtures.postgres_cluster
valkey_instance = bus_fixtures.valkey_instance

STREAM = "nexus:events:cloud"


async def _published(database: str) -> int:
    sessions = session_factory(database)
    async with sessions() as session:
        return await session.scalar(
            sa.select(sa.func.count()).where(event_outbox.c.published_at.is_not(None))
        )


async def test_przekaznik_publikuje_wpis_w_strumieniu(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    sessions = session_factory(database)
    settings = valkey_instance.settings()
    relay = OutboxRelay(database, settings, Metrics("cloud"))
    client = connect(settings)
    try:
        assert await relay.publish_pending() == 0
        envelope = file_event()
        await publish_to_outbox(sessions, [envelope])
        assert await relay.publish_pending() == 1
        entries = await client.xrange(STREAM)
        assert len(entries) == 1
        assert '"id":"' + envelope["id"] in entries[0][1]["envelope"]
        assert await _published(database) == 1
    finally:
        await client.aclose()
        await relay.close()


async def test_pg_notify_budzi_przekaznik_przed_uplywem_sekundy(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    sessions = session_factory(database)
    relay = OutboxRelay(database, valkey_instance.settings())
    task = asyncio.create_task(relay.run())
    try:
        await asyncio.sleep(1.5)  # Przekaźnik ma już nasłuch i zasypia na pustym outboksie.
        started = time.monotonic()
        await publish_to_outbox(sessions, [file_event()])
        await wait_for(lambda: _is(_published(database), 1), timeout=5)
        assert time.monotonic() - started < 0.9
    finally:
        relay.stop()
        await asyncio.wait_for(task, 5)
        await relay.close()


async def _is(awaitable, expected) -> bool:
    return await awaitable == expected


async def test_przerwa_szyny_zwieksza_proby_a_po_powrocie_outbox_sie_oproznia(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    sessions = session_factory(database)
    relay = OutboxRelay(database, valkey_instance.settings())
    await publish_to_outbox(sessions, [file_event() for _ in range(3)])
    valkey_instance.stop()
    with pytest.raises(ValkeyConnectionError):
        await relay.publish_pending()
    async with sessions() as session:
        rows = (
            await session.execute(sa.select(event_outbox.c.attempts, event_outbox.c.last_error))
        ).all()
        assert {r.attempts for r in rows} == {1}
        assert {r.last_error for r in rows} == {"ConnectionError"}
        assert await oldest_pending_seconds(session) > 0
    valkey_instance.start()
    assert await relay.publish_pending() == 3
    await relay.close()


async def test_retencja_usuwa_tylko_stare_opublikowane_wiersze(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    sessions = session_factory(database)
    relay = OutboxRelay(database, valkey_instance.settings())
    await publish_to_outbox(sessions, [file_event(), file_event()])
    await relay.publish_pending()
    await publish_to_outbox(sessions, [file_event()])
    async with sessions() as session, session.begin():
        await session.execute(
            sa.update(event_outbox)
            .where(event_outbox.c.published_at.is_not(None))
            .values(published_at=sa.func.now() - sa.text("interval '8 days'"))
        )
    assert await relay.delete_published() == 2
    async with sessions() as session:
        assert await session.scalar(sa.select(sa.func.count()).select_from(event_outbox)) == 1
    await relay.close()


def test_harmonogram_ponawiania_rosnie_wykladniczo_do_30_s() -> None:
    delay, schedule = 1.0, []
    while sum(schedule) < 300:
        schedule.append(delay)
        delay = next_backoff(delay)
    assert schedule[:6] == [1, 2, 4, 8, 16, 30]
    assert max(schedule) == BACKOFF_MAX_SECONDS


def test_adres_nasluchu_uzywa_sterownika_libpq() -> None:
    dsn = listen_dsn("postgresql+psycopg_async://u@/db?host=/tmp/x&port=5435")
    assert dsn.startswith("postgresql://u@/db")
    assert "host=%2Ftmp%2Fx" in dsn or "host=/tmp/x" in dsn

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
