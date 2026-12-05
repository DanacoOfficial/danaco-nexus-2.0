# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_worker.py
# Responsibility:   Implements test_worker.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import asyncio
import os
import signal
import subprocess
import sys
import time
from typing import Any

import psycopg
from nexus_events import Outbox, OutboxRelay

from nexus_cloud.runtime import Runtime
from nexus_cloud.settings import Settings
from support.events import provisioned_event, stream_entries
from support.postgres import PostgresCluster
from support.process import minimal_process_environment
from support.valkey_instance import ValkeyInstance

WORKER_START = "from nexus_cloud.worker import main; main()"
EXIT_TIMEOUT_SECONDS = 15


async def publish_to_outbox(runtime: Runtime, envelope: dict[str, Any]) -> None:
    async with runtime.sessions() as session, session.begin():
        await Outbox("test").add(session, envelope)


def test_relay_publishes_outbox_row_to_cloud_stream(
    runtime: Runtime, settings: Settings, valkey_server: ValkeyInstance
) -> None:
    envelope = provisioned_event()

    async def scenario() -> int:
        await publish_to_outbox(runtime, envelope)
        relay = OutboxRelay(settings.database_url, settings.event_bus)
        try:
            return await relay.publish_pending()
        finally:
            await relay.close()
            await runtime.close()

    assert asyncio.run(scenario()) == 1
    entries = stream_entries(valkey_server.socket)
    assert [fields["envelope"] for _, fields in entries][-1].count(envelope["id"]) == 1


def wait_until(condition: Any, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.1)
    raise AssertionError("warunek niespełniony w czasie")


def test_worker_process_relays_outbox_and_stops_on_sigterm(
    postgres_cluster: PostgresCluster,
    database_name: str,
    environment: dict[str, str],
    valkey_server: ValkeyInstance,
) -> None:
    envelope = provisioned_event("u-worker")
    process_environment = {**os.environ, **environment}
    worker = subprocess.Popen([sys.executable, "-c", WORKER_START], env=process_environment)
    try:
        with psycopg.connect(postgres_cluster.dsn(database_name), autocommit=True) as connection:
            connection.execute(
                "INSERT INTO app.event_outbox (id, stream, envelope) VALUES (%s, %s, %s::jsonb)",
                (envelope["id"], "test:nexus:events:cloud", psycopg.types.json.Jsonb(envelope)),
            )
            connection.execute("SELECT pg_notify('event_outbox', '')")
            wait_until(lambda: any(
                envelope["id"] in fields["envelope"] for _, fields in stream_entries(valkey_server.socket)
            ))  # fmt: skip
            published = connection.execute(
                "SELECT published_at IS NOT NULL FROM app.event_outbox WHERE id = %s",
                (envelope["id"],),
            ).fetchone()
        assert published == (True,)
        worker.send_signal(signal.SIGTERM)
        assert worker.wait(timeout=EXIT_TIMEOUT_SECONDS) == 0
    finally:
        if worker.poll() is None:
            worker.kill()
            worker.wait()


def test_worker_exits_with_message_on_invalid_configuration() -> None:
    result = subprocess.run(
        [sys.executable, "-c", WORKER_START],
        env=minimal_process_environment(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "DANACO_NEXUS_2_ENVIRONMENT" in result.stderr

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
