# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_consumer.py
# Responsibility:   Implements test_bus_consumer.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import asyncio
import json

import bus_fixtures
import pytest
import sqlalchemy as sa
from bus_fixtures import ValkeyInstance
from bus_support import publish_to_outbox, session_factory, wait_for
from event_samples import FILE_GROUP, file_event
from nexus_events.connection import connect
from nexus_events.consumer import Consumer, ConsumerConfig
from nexus_events.encoding import encode_for_stream
from nexus_events.envelope import encode_envelope
from nexus_events.metrics import Metrics
from nexus_events.relay import OutboxRelay
from nexus_events.tables import processed_events
from prometheus_client import CollectorRegistry

database = bus_fixtures.database
postgres_cluster = bus_fixtures.postgres_cluster
valkey_instance = bus_fixtures.valkey_instance

FAST = ConsumerConfig(claim_min_idle_ms=50, block_ms=200, claim_interval_seconds=0.1)
STREAM = "nexus:events:cloud"
DEAD = f"nexus:events:dead:{FILE_GROUP}"


class Recorder:
    def __init__(self, fail_times: int = 0) -> None:
        self.seen: list[str] = []
        self.fail_times = fail_times
        self.calls = 0

    async def __call__(self, envelope, session) -> None:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RuntimeError("magazyn niedostępny")
        self.seen.append(envelope["id"])


async def _publish(database: str, valkey: ValkeyInstance, envelopes) -> None:
    relay = OutboxRelay(database, valkey.settings())
    await publish_to_outbox(session_factory(database), envelopes)
    await relay.publish_pending()
    await relay.close()


def _consumer(valkey, handler, database=None, metrics=None, config=FAST) -> Consumer:
    sessions = session_factory(database) if database else None
    return Consumer(
        FILE_GROUP,
        handler,
        valkey.settings(),
        session_factory=sessions,
        metrics=metrics,
        config=config,
    )


async def test_zdarzenie_jest_przetworzone_raz_i_potwierdzone(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    envelope = file_event()
    await _publish(database, valkey_instance, [envelope])
    handler, metrics = Recorder(), Metrics("photos", CollectorRegistry())
    consumer = _consumer(valkey_instance, handler, database, metrics)
    await consumer.ensure_groups()
    await consumer.ensure_groups()
    assert await consumer.read_once() == 1
    assert handler.seen == [envelope["id"]]
    pending = await consumer._valkey.xpending(STREAM, FILE_GROUP)
    assert pending["pending"] == 0
    assert 'group="photos.ingest",type="cloud.file.created"} 1.0' in metrics.render().decode()
    await consumer.close()


async def test_podwojne_dostarczenie_daje_jeden_skutek(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    envelope = file_event()
    await _publish(database, valkey_instance, [envelope])
    client = connect(valkey_instance.settings())
    await client.xadd(STREAM, encode_for_stream(encode_envelope(envelope).decode()))
    handler = Recorder()
    consumer = _consumer(valkey_instance, handler, database)
    await consumer.ensure_groups()
    assert await consumer.read_once() == 2
    assert handler.seen == [envelope["id"]]
    async with session_factory(database)() as session:
        count = await session.scalar(sa.select(sa.func.count()).select_from(processed_events))
    assert count == 1
    await client.aclose()
    await consumer.close()


async def test_blad_obslugi_wycofuje_transakcje_i_zostawia_wpis_niepotwierdzony(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    await _publish(database, valkey_instance, [file_event()])
    handler = Recorder(fail_times=1)
    consumer = _consumer(valkey_instance, handler, database)
    await consumer.ensure_groups()
    await consumer.read_once()
    assert (await consumer._valkey.xpending(STREAM, FILE_GROUP))["pending"] == 1
    async with session_factory(database)() as session:
        assert await session.scalar(sa.select(sa.func.count()).select_from(processed_events)) == 0
    await asyncio.sleep(0.1)
    assert await consumer.recover_once() == 1
    assert len(handler.seen) == 1
    assert (await consumer._valkey.xpending(STREAM, FILE_GROUP))["pending"] == 0
    await consumer.close()


async def test_dziesiec_bledow_przenosi_wpis_do_strumienia_martwych(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    envelope = file_event()
    await _publish(database, valkey_instance, [envelope])
    metrics = Metrics("photos", CollectorRegistry())
    consumer = _consumer(valkey_instance, Recorder(fail_times=99), database, metrics)
    await consumer.ensure_groups()
    await consumer.read_once()
    for _ in range(9):
        await asyncio.sleep(0.06)
        await consumer.recover_once()
    dead = await consumer._valkey.xrange(DEAD)
    assert len(dead) == 1
    fields = dead[0][1]
    assert json.loads(fields["envelope"])["id"] == envelope["id"]
    assert fields["group"] == FILE_GROUP
    assert fields["error"] == "RuntimeError"
    assert fields["failed_at"].endswith("Z")
    assert (await consumer._valkey.xpending(STREAM, FILE_GROUP))["pending"] == 0
    assert f'nexus_events_dead_total{{component="photos",group="{FILE_GROUP}"}} 1.0' in (
        metrics.render().decode()
    )
    await consumer.close()


async def test_niepoprawna_koperta_trafia_od_razu_do_martwych(
    valkey_instance: ValkeyInstance,
) -> None:
    client = connect(valkey_instance.settings())
    await client.xadd(STREAM, {"envelope": "{nie json"})
    consumer = _consumer(valkey_instance, Recorder())
    await consumer.ensure_groups()
    await consumer.read_once()
    assert len(await client.xrange(DEAD)) == 1
    await client.aclose()
    await consumer.close()


async def test_wyzsza_wersja_danych_zwieksza_licznik_i_jest_dostarczona(
    valkey_instance: ValkeyInstance,
) -> None:
    envelope = {**file_event(), "data_version": 2}
    client = connect(valkey_instance.settings())
    await client.xadd(STREAM, encode_for_stream(envelope))
    handler, metrics = Recorder(), Metrics("photos", CollectorRegistry())
    consumer = _consumer(valkey_instance, handler, None, metrics)
    await consumer.ensure_groups()
    await consumer.read_once()
    assert handler.seen == [envelope["id"]]
    assert "nexus_events_unknown_version_total" in metrics.render().decode()
    assert 'type="cloud.file.created"} 1.0' in metrics.render().decode()
    await client.aclose()
    await consumer.close()


async def test_deduplikacja_kluczem_bez_bazy_i_ponowienie_po_bledzie(
    valkey_instance: ValkeyInstance,
) -> None:
    envelope = file_event()
    client = connect(valkey_instance.settings())
    for _ in range(2):
        await client.xadd(STREAM, encode_for_stream(envelope))
    handler = Recorder(fail_times=1)
    consumer = _consumer(valkey_instance, handler)
    await consumer.ensure_groups()
    await consumer.read_once()
    await asyncio.sleep(0.1)
    await consumer.recover_once()
    assert handler.seen == [envelope["id"]]
    key = f"nexus:dedup:{FILE_GROUP}:{envelope['id']}"
    assert await client.get(key) == "done"
    assert 0 < await client.ttl(key) <= 691200
    await client.aclose()
    await consumer.close()


async def test_usuniety_z_strumienia_wpis_oczekujacy_jest_potwierdzany(
    valkey_instance: ValkeyInstance,
) -> None:
    client = connect(valkey_instance.settings())
    consumer = _consumer(valkey_instance, Recorder(fail_times=9))
    await consumer.ensure_groups()
    entry_id = await client.xadd(STREAM, encode_for_stream(file_event()))
    await consumer.read_once()
    await client.xdel(STREAM, entry_id)
    await asyncio.sleep(0.1)
    await consumer.recover_once()
    assert (await client.xpending(STREAM, FILE_GROUP))["pending"] == 0
    await client.aclose()
    await consumer.close()


async def test_brak_grupy_po_utracie_strumienia_jest_zakladany_ponownie(
    valkey_instance: ValkeyInstance,
) -> None:
    client = connect(valkey_instance.settings())
    consumer = _consumer(valkey_instance, Recorder())
    await consumer.ensure_groups()
    await client.delete(STREAM)
    assert await consumer.read_once() == 0
    assert any(g["name"] == FILE_GROUP for g in await client.xinfo_groups(STREAM))
    await client.aclose()
    await consumer.close()


async def test_petla_run_przetwarza_i_zatrzymuje_sie(
    valkey_instance: ValkeyInstance,
) -> None:
    client = connect(valkey_instance.settings())
    handler = Recorder()
    consumer = _consumer(valkey_instance, handler, metrics=Metrics("photos", CollectorRegistry()))
    task = asyncio.create_task(consumer.run())
    await asyncio.sleep(0.3)
    await client.xadd(STREAM, encode_for_stream(file_event()))

    async def done() -> bool:
        return len(handler.seen) == 1

    await wait_for(done, 5)
    consumer.stop()
    await asyncio.wait_for(task, 5)
    await client.aclose()
    await consumer.close()


async def test_nieznana_grupa_jest_odrzucona(valkey_instance: ValkeyInstance) -> None:
    from nexus_events.registry import RegistryViolationError

    with pytest.raises(RegistryViolationError):
        Consumer("nie.ma", Recorder(), valkey_instance.settings())


async def test_limit_czasu_odczytu_jest_dluzszy_niz_oczekiwanie_na_nowe_wpisy(
    valkey_instance: ValkeyInstance,
) -> None:
    consumer = _consumer(valkey_instance, Recorder(), config=ConsumerConfig())
    timeout = consumer._valkey.connection_pool.connection_kwargs["socket_timeout"]
    assert timeout > ConsumerConfig().block_ms / 1000
    await consumer.close()


async def test_petla_run_przetrwa_przerwe_szyny(valkey_instance: ValkeyInstance) -> None:
    handler = Recorder()
    consumer = _consumer(valkey_instance, handler)
    task = asyncio.create_task(consumer.run())
    await asyncio.sleep(0.3)
    valkey_instance.stop()
    await asyncio.sleep(0.5)
    valkey_instance.start()
    client = connect(valkey_instance.settings())
    await client.xadd(STREAM, encode_for_stream(file_event()))

    async def done() -> bool:
        return len(handler.seen) == 1

    await wait_for(done, 10)
    consumer.stop()
    await asyncio.wait_for(task, 5)
    await client.aclose()
    await consumer.close()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
