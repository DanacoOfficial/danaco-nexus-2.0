# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_acl_instance.py
# Responsibility:   Implements test_bus_acl_instance.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Biblioteka na instancji Valkey z prawdziwym `users.acl`: używa wyłącznie dozwolonych poleceń."""

import hashlib
import shutil
import tempfile
from collections.abc import Iterator
from pathlib import Path

import bus_fixtures
import pytest
from bus_fixtures import VALKEY, ValkeyInstance, run_valkey
from bus_support import publish_to_outbox, session_factory
from event_samples import FILE_GROUP, file_event
from nexus_events.acl import HASH_PLACEHOLDER, user_rules
from nexus_events.connection import connect
from nexus_events.consumer import Consumer, ConsumerConfig
from nexus_events.encoding import encode_for_stream
from nexus_events.health import check_bus
from nexus_events.metrics import Metrics
from nexus_events.registry import default_registry
from nexus_events.relay import OutboxRelay
from valkey.exceptions import NoPermissionError

database = bus_fixtures.database
postgres_cluster = bus_fixtures.postgres_cluster

PASSWORDS = {"cloud": "c" * 40, "photos": "p" * 40}
ADMIN = "nexus_admin"


def _acl_text() -> str:
    registry = default_registry()
    lines = ["user default off"]
    for component, password in PASSWORDS.items():
        rules = [
            f"#{hashlib.sha256(password.encode()).hexdigest()}" if r == HASH_PLACEHOLDER else r
            for r in user_rules(registry, component, "produkcja")
        ]
        lines.append(" ".join(("user", f"nexus_{component}", *rules)))
    return "\n".join(lines) + "\n"


@pytest.fixture
def acl_valkey() -> Iterator[ValkeyInstance]:
    if VALKEY is None:
        pytest.skip("brak valkey-server w PATH")
    root = Path(tempfile.mkdtemp(prefix="nx-vk-"))
    acl_file = root / "users.acl"
    acl_file.write_text(_acl_text(), encoding="utf-8")
    try:
        yield from run_valkey(root, acl_file)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _settings(valkey: ValkeyInstance, component: str):
    return valkey.settings(username=f"nexus_{component}", password=PASSWORDS[component])


async def test_przekaznik_i_konsument_dzialaja_w_ramach_acl_skladnika(
    database: str, acl_valkey: ValkeyInstance
) -> None:
    envelope = file_event()
    await publish_to_outbox(session_factory(database), [envelope])
    relay = OutboxRelay(database, _settings(acl_valkey, "cloud"))
    assert await relay.publish_pending() == 1
    await relay.close()
    seen: list[str] = []

    async def handler(received, session) -> None:
        seen.append(received["id"])

    metrics = Metrics("photos")
    consumer = Consumer(
        FILE_GROUP,
        handler,
        _settings(acl_valkey, "photos"),
        metrics=metrics,
        config=ConsumerConfig(block_ms=200),
    )
    await consumer.ensure_groups()
    assert await consumer.read_once() == 1
    assert seen == [envelope["id"]]
    await consumer.refresh_metrics()
    report = await check_bus(connect(_settings(acl_valkey, "photos")), None, [consumer])
    assert report["status"] == "ok"
    assert "nexus_events_pending" in metrics.render().decode()
    await consumer.close()


async def test_konsument_przenosi_martwy_wpis_w_ramach_acl(acl_valkey: ValkeyInstance) -> None:
    async def failing(received, session) -> None:
        raise RuntimeError("błąd")

    publisher = connect(_settings(acl_valkey, "cloud"))
    await publisher.xadd("nexus:events:cloud", encode_for_stream(file_event()))
    config = ConsumerConfig(max_deliveries=1, block_ms=200)
    consumer = Consumer(FILE_GROUP, failing, _settings(acl_valkey, "photos"), config=config)
    await consumer.ensure_groups()
    await consumer.read_once()
    assert (await consumer._valkey.xpending("nexus:events:cloud", FILE_GROUP))["pending"] == 0
    await publisher.aclose()
    await consumer.close()


async def test_skladnik_nie_publikuje_do_cudzego_strumienia(acl_valkey: ValkeyInstance) -> None:
    client = connect(_settings(acl_valkey, "cloud"))
    with pytest.raises(NoPermissionError):
        await client.xadd("nexus:events:mail", {"envelope": "{}"})
    await client.aclose()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
