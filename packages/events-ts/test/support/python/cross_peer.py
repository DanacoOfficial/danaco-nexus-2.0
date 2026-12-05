# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-ts/test/support/python/cross_peer.py
# Responsibility:   Implements cross_peer.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Partner testu krzyżowego: publikuje albo odbiera zdarzenie biblioteką nexus-events (Python).

Użycie: python cross_peer.py publish <adres bazy> <gniazdo Valkey>
        python cross_peer.py consume <adres bazy> <gniazdo Valkey>
Wynik na standardowym wyjściu: JSON z polami `id` i `bytes` (koperta zakodowana przez encode_envelope).
"""

import asyncio
import json
import sys

from nexus_events.config import EventBusSettings
from nexus_events.consumer import Consumer, ConsumerConfig
from nexus_events.envelope import build_event, encode_envelope
from nexus_events.outbox import Outbox
from nexus_events.relay import OutboxRelay
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

GROUP = "photos.ingest"
CONSUME_TIMEOUT_SECONDS = 30


def report(envelope: dict) -> None:
    print(json.dumps({"id": envelope["id"], "bytes": encode_envelope(envelope).decode("utf-8")}))


async def publish(database_url: str, socket_path: str) -> None:
    settings = EventBusSettings(environment="produkcja", valkey_socket=socket_path)
    envelope = build_event(
        "cloud.file.created",
        source="nexus-cloud/worker",
        subject="6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
        data={
            "object_id": "48211",
            "node_type": "file",
            "size_bytes": 48211,
            "mime_type": "image/jpeg",
            "parent_id": "3310",
            "etag": "zażółć-6512ab",
        },
    )
    sessions = async_sessionmaker(create_async_engine(database_url), expire_on_commit=False)
    async with sessions() as session, session.begin():
        await Outbox("produkcja").add(session, envelope)
    relay = OutboxRelay(database_url, settings)
    await relay.publish_pending()
    await relay.close()
    report(envelope)


async def consume(database_url: str, socket_path: str) -> None:
    settings = EventBusSettings(environment="produkcja", valkey_socket=socket_path)
    sessions = async_sessionmaker(create_async_engine(database_url), expire_on_commit=False)
    received: list[dict] = []

    async def handler(envelope, session) -> None:
        received.append(envelope)

    consumer = Consumer(
        GROUP, handler, settings, session_factory=sessions, config=ConsumerConfig(block_ms=200)
    )
    await consumer.ensure_groups()
    task = asyncio.create_task(consumer.run())
    try:
        async with asyncio.timeout(CONSUME_TIMEOUT_SECONDS):
            while not received:
                await asyncio.sleep(0.05)
    finally:
        consumer.stop()
        await asyncio.wait_for(task, 10)
        await consumer.close()
    report(received[0])


def main(mode: str, database_url: str, socket_path: str) -> None:
    url = str(make_url(database_url).set(drivername="postgresql+psycopg"))
    asyncio.run({"publish": publish, "consume": consume}[mode](url, socket_path))


main(*sys.argv[1:4])

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
