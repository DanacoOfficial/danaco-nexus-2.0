# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/worker.py
# Responsibility:   Implements worker.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Proces roboczy czatu: relay zdarzeń `event_outbox` do strumienia `nexus:events:chat`.

Zmiany usługi zapisują zdarzenia `chat.*` w `event_outbox` w tej samej transakcji; relay zdarzeń
publikuje je na szynie zdarzeń po zatwierdzeniu i usuwa opublikowane wiersze po okresie
przechowywania. Konsument grupy `chat.events` (zdarzenia `identity.*`) powstaje razem
z konfiguracją tożsamości.
"""

import asyncio
import logging
import signal

from nexus_events import Metrics, OutboxRelay

from nexus_chat.config import Settings, SettingsError

LOGGER = logging.getLogger("nexus_chat.worker")
COMPONENT = "chat"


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


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
