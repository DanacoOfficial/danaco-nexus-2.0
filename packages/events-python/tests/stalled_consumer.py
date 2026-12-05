# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/stalled_consumer.py
# Responsibility:   Implements stalled_consumer.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Proces testowy: konsument, który pobiera wpis i zawisa w obsłudze, dopóki go nie zabito.

Użycie: python stalled_consumer.py <adres bazy> <gniazdo Valkey> <plik gotowości>
"""

import asyncio
import sys
from pathlib import Path

from nexus_events.config import EventBusSettings
from nexus_events.consumer import Consumer
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

GROUP = "photos.ingest"


async def main(database_url: str, socket_path: str, ready_file: str) -> None:
    async def hang(envelope, session) -> None:
        Path(ready_file).write_text(envelope["id"], encoding="utf-8")
        await asyncio.sleep(3600)

    sessions = async_sessionmaker(create_async_engine(database_url), expire_on_commit=False)
    settings = EventBusSettings(environment="produkcja", valkey_socket=socket_path)
    consumer = Consumer(GROUP, hang, settings, session_factory=sessions)
    await consumer.ensure_groups()
    await consumer.run()


asyncio.run(main(*sys.argv[1:4]))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
