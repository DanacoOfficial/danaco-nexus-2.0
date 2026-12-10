# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/worker.py
# Responsibility:   Implements worker.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Proces roboczy: relay `event_outbox` — Valkey Streams (`nexus:events:cloud`) i okresowe sprzątanie
bazy (`nexus_cloud.maintenance`) oraz konsument grupy `cloud.events` (`nexus_cloud.identity_events`).
"""

import asyncio
import logging
import signal

from nexus_events import Metrics, OutboxRelay
from nexus_events.consumer import Consumer

from nexus_cloud import identity_events, maintenance
from nexus_cloud.metrics import COMPONENT
from nexus_cloud.runtime import Runtime
from nexus_cloud.settings import Settings, SettingsError

LOGGER = logging.getLogger("nexus_cloud.worker")


async def run(settings: Settings) -> None:
    metrics = Metrics(COMPONENT)
    relay = OutboxRelay(settings.database_url, settings.event_bus, metrics)
    runtime = Runtime.open(settings)
    consumer = Consumer(
        "cloud.events",
        identity_events.handler(runtime),
        settings.event_bus,
        session_factory=runtime.sessions,
        metrics=metrics,
    )
    stop = asyncio.Event()

    def shutdown() -> None:
        stop.set()
        relay.stop()
        consumer.stop()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, shutdown)
    cleanup = asyncio.create_task(maintenance.run_forever(runtime.sessions, stop))
    consuming = asyncio.create_task(consumer.run())
    try:
        await relay.run()
    finally:
        stop.set()
        consumer.stop()
        await cleanup
        await asyncio.gather(consuming, return_exceptions=True)
        await consumer.close()
        await relay.close()
        await runtime.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    try:
        settings = Settings.from_environment()
    except SettingsError as error:
        raise SystemExit(f"konfiguracja procesu roboczego niepoprawna: {error}") from error
    asyncio.run(run(settings))


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
