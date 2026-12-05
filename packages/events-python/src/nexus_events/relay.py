# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/relay.py
# Responsibility:   Implements relay.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Przekaźnik `event_outbox` — Valkey Streams.

Wiersze są brane partiami `FOR UPDATE SKIP LOCKED`, publikowane `XADD … MINID ~` i oznaczane
jako opublikowane w tej samej transakcji. Awaria po `XADD`, a przed `COMMIT` daje duplikat
w strumieniu, który odbiorca usuwa po `id` koperty (`processed_events`).
"""

import asyncio
import logging
import time
from typing import Any

import psycopg
import sqlalchemy as sa
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from nexus_events.config import EventBusSettings
from nexus_events.connection import connect
from nexus_events.encoding import encode_for_stream
from nexus_events.metrics import Metrics
from nexus_events.streams import RETENTION_SECONDS
from nexus_events.tables import OUTBOX_CHANNEL, event_outbox

LOGGER = logging.getLogger("nexus_events.relay")
BATCH_SIZE = 100
IDLE_WAKE_SECONDS = 1.0
BACKOFF_START_SECONDS = 1.0
BACKOFF_MAX_SECONDS = 30.0
CLEANUP_INTERVAL_SECONDS = 3600.0


def next_backoff(current: float) -> float:
    """Ponawianie 1, 2, 4 … do 30 s."""
    return min(current * 2, BACKOFF_MAX_SECONDS)


def listen_dsn(database_url: str) -> str:
    """Funkcja zwraca adres libpq (sterownik `psycopg` bez przyrostka asynchronicznego) dla
    `LISTEN`."""
    url = make_url(database_url).set(drivername="postgresql")
    return url.render_as_string(hide_password=False)


def _error_label(error: BaseException) -> str:
    """Funkcja zwraca opis błędu bez treści danych: samą klasę wyjątku."""
    return type(error).__name__


class OutboxRelay:
    def __init__(
        self,
        database_url: str,
        settings: EventBusSettings,
        metrics: Metrics | None = None,
        *,
        batch_size: int = BATCH_SIZE,
    ):
        self._database_url = database_url
        self._settings = settings
        self._metrics = metrics
        self._batch_size = batch_size
        self._engine: AsyncEngine = create_async_engine(database_url)
        self._sessions = async_sessionmaker(self._engine, expire_on_commit=False)
        self._valkey = connect(settings)
        self._wake = asyncio.Event()
        self._stopping = False

    async def close(self) -> None:
        self._stopping = True
        await self._valkey.aclose()
        await self._engine.dispose()

    def stop(self) -> None:
        self._stopping = True
        self._wake.set()

    async def run(self) -> None:
        listener = asyncio.create_task(self._listen())
        cleanup = asyncio.create_task(self._cleanup_periodically())
        backoff = BACKOFF_START_SECONDS
        try:
            while not self._stopping:
                try:
                    published = await self.publish_pending()
                except Exception as error:  # noqa: BLE001 - przekaźnik ma przetrwać każdą awarię
                    LOGGER.warning(
                        "publikacja nieudana: %s; ponowienie za %.0f s",
                        _error_label(error),
                        backoff,
                    )
                    await asyncio.sleep(backoff)
                    backoff = next_backoff(backoff)
                    continue
                backoff = BACKOFF_START_SECONDS
                if published == 0:
                    await self._sleep_until_wake()
        finally:
            listener.cancel()
            cleanup.cancel()
            await asyncio.gather(listener, cleanup, return_exceptions=True)

    async def _sleep_until_wake(self) -> None:
        self._wake.clear()
        try:
            await asyncio.wait_for(self._wake.wait(), IDLE_WAKE_SECONDS)
        except TimeoutError:
            pass

    async def _listen(self) -> None:
        """Budzi pętlę po `pg_notify`; po zerwaniu połączenia próbuje ponownie, a w tym czasie
        pętlę budzi i tak sekundowy zegar."""
        while not self._stopping:
            try:
                async with await psycopg.AsyncConnection.connect(
                    listen_dsn(self._database_url), autocommit=True
                ) as connection:
                    await connection.execute(f"LISTEN {OUTBOX_CHANNEL}")
                    async for _ in connection.notifies():
                        self._wake.set()
            except (psycopg.Error, OSError) as error:
                LOGGER.warning("nasłuch pg_notify przerwany: %s", _error_label(error))
                await asyncio.sleep(BACKOFF_START_SECONDS)

    async def publish_pending(self) -> int:
        """Jedna partia: zwraca liczbę opublikowanych wierszy; błąd Valkey po stronie
        wywołującego."""
        async with self._sessions() as session, session.begin():
            rows = (
                await session.execute(
                    sa.select(event_outbox.c.id, event_outbox.c.stream, event_outbox.c.envelope)
                    .where(event_outbox.c.published_at.is_(None))
                    .order_by(event_outbox.c.created_at, event_outbox.c.id)
                    .limit(self._batch_size)
                    .with_for_update(skip_locked=True)
                )
            ).all()
            if not rows:
                await self._record_oldest(session)
                return 0
            results = await self._xadd_all(rows)
            await self._store_results(session, rows, results)
            await self._record_oldest(session)
        failure = next((r for r in results if isinstance(r, BaseException)), None)
        if failure is not None:
            raise failure
        return len(rows)

    async def _xadd_all(self, rows: list[Any]) -> list[Any]:
        minid = f"{int((time.time() - RETENTION_SECONDS) * 1000)}-0"
        pipeline = self._valkey.pipeline(transaction=False)
        for row in rows:
            fields = encode_for_stream(row.envelope)
            pipeline.xadd(row.stream, fields, id="*", minid=minid, approximate=True)
        try:
            return list(await pipeline.execute(raise_on_error=False))
        except Exception as error:  # noqa: BLE001 - brak połączenia dotyczy całej partii
            return [error] * len(rows)

    async def _store_results(self, session: Any, rows: list[Any], results: list[Any]) -> None:
        for row, result in zip(rows, results, strict=True):
            if isinstance(result, BaseException):
                await session.execute(
                    sa.update(event_outbox)
                    .where(event_outbox.c.id == row.id)
                    .values(attempts=event_outbox.c.attempts + 1, last_error=_error_label(result))
                )
                continue
            await session.execute(
                sa.update(event_outbox)
                .where(event_outbox.c.id == row.id)
                .values(published_at=sa.func.now(), last_error=None)
            )
            if self._metrics:
                self._metrics.inc_published(row.envelope["type"])

    async def _record_oldest(self, session: Any) -> None:
        if not self._metrics:
            return
        age = await oldest_pending_seconds(session)
        self._metrics.set_outbox_oldest(age)

    async def delete_published(self, older_than_seconds: int = RETENTION_SECONDS) -> int:
        async with self._sessions() as session, session.begin():
            result = await session.execute(
                sa.delete(event_outbox).where(
                    event_outbox.c.published_at
                    < sa.func.now() - sa.text(f"interval '{int(older_than_seconds)} seconds'")
                )
            )
            return result.rowcount

    async def _cleanup_periodically(self) -> None:
        while not self._stopping:
            try:
                await self.delete_published()
            except Exception as error:  # noqa: BLE001 - sprzątanie nie zatrzymuje publikacji
                LOGGER.warning("sprzątanie outboksu nieudane: %s", _error_label(error))
            await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)


async def oldest_pending_seconds(session: Any) -> float:
    """Wiek najstarszego nieopublikowanego wiersza w sekundach; 0, gdy outbox jest pusty."""
    value = await session.scalar(
        sa.select(
            sa.func.coalesce(
                sa.func.extract("epoch", sa.func.now() - sa.func.min(event_outbox.c.created_at)), 0
            )
        ).where(event_outbox.c.published_at.is_(None))
    )
    return float(value)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
