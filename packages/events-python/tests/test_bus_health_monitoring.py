# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_health_monitoring.py
# Responsibility:   Implements test_bus_health_monitoring.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import asyncio
import time

import bus_fixtures
import sqlalchemy as sa
from bus_fixtures import ValkeyInstance
from bus_support import publish_to_outbox, session_factory
from event_samples import FILE_GROUP, file_event
from nexus_events.connection import connect
from nexus_events.consumer import Consumer, ConsumerConfig
from nexus_events.encoding import encode_for_stream
from nexus_events.health import ERROR_SECONDS, WARNING_SECONDS, check_bus, level_for
from nexus_events.metrics import Metrics
from nexus_events.monitoring import entry_age_seconds
from nexus_events.tables import event_outbox
from prometheus_client import CollectorRegistry

database = bus_fixtures.database
postgres_cluster = bus_fixtures.postgres_cluster
valkey_instance = bus_fixtures.valkey_instance

STREAM = "nexus:events:cloud"
FAST = ConsumerConfig(block_ms=200, claim_min_idle_ms=50)


async def _failing(envelope, session) -> None:
    raise RuntimeError("błąd")


def test_wiek_wpisu_z_milisekund_identyfikatora() -> None:
    now = time.time()
    assert 9 < entry_age_seconds(f"{int((now - 10) * 1000)}-0", now) < 11
    assert entry_age_seconds(f"{int((now + 50) * 1000)}-0", now) == 0.0


def test_progi_poziomow_gotowosci() -> None:
    assert level_for(WARNING_SECONDS) == "ok"
    assert level_for(WARNING_SECONDS + 1) == "warning"
    assert level_for(ERROR_SECONDS + 1) == "error"


async def test_metryki_grupy_liczą_niepotwierdzone_i_niedostarczone_wpisy(
    valkey_instance: ValkeyInstance,
) -> None:
    client = connect(valkey_instance.settings())
    metrics = Metrics("photos", CollectorRegistry())
    consumer = Consumer(
        FILE_GROUP, _failing, valkey_instance.settings(), metrics=metrics, config=FAST
    )
    await consumer.ensure_groups()
    await client.xadd(STREAM, encode_for_stream(file_event()))
    await consumer.refresh_metrics()
    lag_idle = metrics.render().decode()
    assert f'nexus_events_lag_seconds{{component="photos",group="{FILE_GROUP}"}}' in lag_idle
    await consumer.read_once()
    await asyncio.sleep(1.1)
    await consumer.refresh_metrics()
    text = metrics.render().decode()
    assert f'nexus_events_pending{{component="photos",group="{FILE_GROUP}"}} 1.0' in text
    lag_line = next(
        line for line in text.splitlines() if line.startswith("nexus_events_lag_seconds{")
    )
    assert float(lag_line.rsplit(" ", 1)[1]) >= 1.0
    assert f'nexus_events_stream_bytes{{component="photos",stream="{STREAM}"}}' in text
    await client.aclose()
    await consumer.close()


async def test_stan_niedostarczonych_wpisow_dla_grupy_bez_odczytu(
    valkey_instance: ValkeyInstance,
) -> None:
    client = connect(valkey_instance.settings())
    consumer = Consumer(FILE_GROUP, _failing, valkey_instance.settings(), config=FAST)
    await consumer.ensure_groups()
    await client.xadd(STREAM, encode_for_stream(file_event()))
    await asyncio.sleep(1.1)
    report = await check_bus(client, None, [consumer])
    assert report["group_lag_seconds"][FILE_GROUP] >= 1.0
    assert report["status"] == "ok"
    await client.aclose()
    await consumer.close()


async def test_gotowosc_ostrzega_o_starym_wierszu_outboksu(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    sessions = session_factory(database)
    client = connect(valkey_instance.settings())
    report = await check_bus(client, sessions)
    assert report == {
        "status": "ok",
        "valkey": True,
        "outbox_oldest_seconds": 0.0,
        "group_lag_seconds": {},
    }
    await publish_to_outbox(sessions, [file_event()])
    for age, status in ((WARNING_SECONDS + 60, "warning"), (ERROR_SECONDS + 60, "error")):
        async with sessions() as session, session.begin():
            await session.execute(
                sa.update(event_outbox).values(
                    created_at=sa.func.now() - sa.text(f"interval '{int(age)} seconds'")
                )
            )
        assert (await check_bus(client, sessions))["status"] == status
    await client.aclose()


async def test_gotowosc_zglasza_blad_przy_braku_szyny(valkey_instance: ValkeyInstance) -> None:
    client = connect(valkey_instance.settings())
    valkey_instance.stop()
    assert await check_bus(client, None) == {"status": "error", "valkey": False}
    await client.aclose()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
