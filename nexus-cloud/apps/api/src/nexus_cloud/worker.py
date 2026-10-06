"""Proces roboczy: przekaźnik `event_outbox` → Valkey Streams (`nexus:events:cloud`)."""

import asyncio
import logging
import signal

from nexus_events import Metrics, OutboxRelay

from nexus_cloud.metrics import COMPONENT
from nexus_cloud.settings import Settings, SettingsError

LOGGER = logging.getLogger("nexus_cloud.worker")


async def run(settings: Settings) -> None:
    relay = OutboxRelay(settings.database_url, settings.event_bus, Metrics(COMPONENT))
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, relay.stop)
    try:
        await relay.run()
    finally:
        await relay.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    try:
        settings = Settings.from_environment()
    except SettingsError as error:
        raise SystemExit(f"konfiguracja procesu roboczego niepoprawna: {error}") from error
    asyncio.run(run(settings))
