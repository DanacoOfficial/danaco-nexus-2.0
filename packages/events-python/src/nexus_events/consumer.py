# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/consumer.py
# Responsibility:   Implements consumer.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Konsument grupy Valkey Streams: skutek z idempotencją, `XACK` po trwałym skutku, przejmowanie
wpisów porzuconych (`XAUTOCLAIM`) i strumień martwych wpisów po 10 nieudanych dostarczeniach."""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from valkey.exceptions import ResponseError, ValkeyError

from nexus_events.config import EventBusSettings, consumer_name
from nexus_events.connection import connect
from nexus_events.encoding import ENVELOPE_FIELD
from nexus_events.envelope import InvalidEnvelopeError, parse_envelope
from nexus_events.metrics import Metrics
from nexus_events.monitoring import refresh_group_metrics
from nexus_events.registry import EventRegistry, default_registry
from nexus_events.streams import (
    DEDUP_TTL_SECONDS,
    dead_stream_name,
    dedup_key,
    stream_name,
)
from nexus_events.tables import processed_events

LOGGER = logging.getLogger("nexus_events.consumer")
DEAD_RETENTION_SECONDS = 30 * 24 * 3600
# Wpis bezczynny 60 s jest przejmowany przy najbliższym przebiegu; przy odstępie 30 s najgorszy
# przypadek to 90 s, czyli dokładnie próg kryterium, dlatego odstęp jest krótszy (najwyżej 80 s).
CLAIM_INTERVAL_SECONDS = 20.0
READ_MARGIN_SECONDS = 10.0
RECONNECT_START_SECONDS = 1.0
RECONNECT_MAX_SECONDS = 30.0
AFTER_COMMIT_KEY = "after_commit"
DEDUP_STARTED = "started"
DEDUP_DONE = "done"

Handler = Callable[[dict[str, Any], AsyncSession | None], Awaitable[None]]
AfterCommit = Callable[[], Awaitable[None]]


def after_commit(session: AsyncSession, callback: AfterCommit) -> None:
    """Rejestruje wywołanie wykonywane po `COMMIT` skutku, a przed `XACK` (na przykład wysyłka
    potwierdzenia)."""
    session.info.setdefault(AFTER_COMMIT_KEY, []).append(callback)


@dataclass(frozen=True)
class ConsumerConfig:
    max_deliveries: int = 10
    claim_min_idle_ms: int = 60_000
    claim_interval_seconds: float = CLAIM_INTERVAL_SECONDS
    metrics_interval_seconds: float = 15.0
    batch_size: int = 100
    block_ms: int = 5_000


class Consumer:
    """Gdy podano `session_factory`, skutek i `processed_events` są w jednej transakcji bazy;
    bez niej deduplikacja idzie kluczem `nexus:dedup:<grupa>:<id>` w Valkey."""

    def __init__(
        self,
        group: str,
        handler: Handler,
        settings: EventBusSettings,
        *,
        session_factory: async_sessionmaker[AsyncSession] | None = None,
        streams: tuple[str, ...] | None = None,
        metrics: Metrics | None = None,
        registry: EventRegistry | None = None,
        config: ConsumerConfig | None = None,
    ):
        self.group = group
        self._handler = handler
        self._settings = settings
        self._sessions = session_factory
        self._registry = registry or default_registry()
        owners = streams or self._registry.streams_of_group(group)
        self.streams = tuple(stream_name(settings.environment, owner) for owner in owners)
        self._dead_stream = dead_stream_name(settings.environment, group)
        self._metrics = metrics
        self._config = config or ConsumerConfig()
        self._valkey = connect(settings, self._config.block_ms / 1000 + READ_MARGIN_SECONDS)
        self._name = consumer_name()
        self._stopping = False

    async def close(self) -> None:
        self._stopping = True
        await self._valkey.aclose()

    def stop(self) -> None:
        self._stopping = True

    async def ensure_groups(self) -> None:
        for stream in self.streams:
            try:
                await self._valkey.xgroup_create(stream, self.group, id="0", mkstream=True)
            except ResponseError as error:
                if not str(error).startswith("BUSYGROUP"):
                    raise

    async def run(self) -> None:
        await self.ensure_groups()
        background = [
            asyncio.create_task(self._recover_periodically()),
            asyncio.create_task(self._refresh_periodically()),
        ]
        backoff = RECONNECT_START_SECONDS
        try:
            while not self._stopping:
                try:
                    await self.read_once()
                    backoff = RECONNECT_START_SECONDS
                except (ValkeyError, OSError) as error:
                    LOGGER.warning("odczyt szyny nieudany: %s", type(error).__name__)
                    await asyncio.sleep(backoff)
                    backoff = min(backoff * 2, RECONNECT_MAX_SECONDS)
        finally:
            for task in background:
                task.cancel()
            await asyncio.gather(*background, return_exceptions=True)

    async def read_once(self) -> int:
        """Jedno wywołanie `XREADGROUP` na wszystkich strumieniach; zwraca liczbę wpisów."""
        try:
            batches = await self._valkey.xreadgroup(
                self.group,
                self._name,
                {stream: ">" for stream in self.streams},
                count=self._config.batch_size,
                block=self._config.block_ms,
            )
        except ResponseError as error:
            if not str(error).startswith("NOGROUP"):
                raise
            await self.ensure_groups()
            return 0
        handled = 0
        for stream, entries in batches or []:
            for entry_id, fields in entries:
                await self._handle_entry(stream, entry_id, fields)
                handled += 1
        return handled

    async def recover_once(self) -> int:
        """Przejmuje wpisy bezczynne dłużej niż `claim_min_idle_ms` i przetwarza je ponownie."""
        recovered = 0
        for stream in self.streams:
            cursor = "0-0"
            while True:
                reply = await self._valkey.xautoclaim(
                    stream,
                    self.group,
                    self._name,
                    min_idle_time=self._config.claim_min_idle_ms,
                    start_id=cursor,
                    count=self._config.batch_size,
                )
                cursor, entries = reply[0], reply[1]
                deleted = reply[2] if len(reply) > 2 else []
                if deleted:
                    await self._valkey.xack(stream, self.group, *deleted)
                for entry_id, fields in entries:
                    await self._handle_entry(stream, entry_id, fields)
                    recovered += 1
                if cursor in ("0-0", b"0-0"):
                    break
        return recovered

    async def _recover_periodically(self) -> None:
        while not self._stopping:
            try:
                await self.recover_once()
            except Exception as error:  # noqa: BLE001 - przejmowanie ma przetrwać chwilową awarię
                LOGGER.warning("przejmowanie wpisów nieudane: %s", type(error).__name__)
            await asyncio.sleep(self._config.claim_interval_seconds)

    async def _refresh_periodically(self) -> None:
        while not self._stopping:
            try:
                await self.refresh_metrics()
            except Exception as error:  # noqa: BLE001 - metryki nie mogą zatrzymać konsumpcji
                LOGGER.warning("odświeżenie metryk nieudane: %s", type(error).__name__)
            await asyncio.sleep(self._config.metrics_interval_seconds)

    async def refresh_metrics(self) -> None:
        if self._metrics:
            await refresh_group_metrics(self._valkey, self._metrics, self.group, self.streams)

    async def _handle_entry(self, stream: str, entry_id: str, fields: Mapping[str, str]) -> None:
        raw = fields.get(ENVELOPE_FIELD, "")
        try:
            envelope = parse_envelope(raw)
        except InvalidEnvelopeError as error:
            LOGGER.error("niepoprawna koperta %s w %s: %s", entry_id, stream, error)
            await self._dead_letter(stream, entry_id, raw, "InvalidEnvelopeError")
            return
        self._note_version(envelope)
        try:
            await self._apply(envelope)
        except Exception as error:  # noqa: BLE001 - błąd obsługi zlicza kolejne dostarczenie
            LOGGER.warning("obsługa %s nieudana: %s", envelope["id"], type(error).__name__)
            await self._after_failure(stream, entry_id, raw, error)
            return
        await self._valkey.xack(stream, self.group, entry_id)

    def _note_version(self, envelope: Mapping[str, Any]) -> None:
        known = self._registry.types.get(envelope["type"])
        if known and envelope["data_version"] > known.data_version and self._metrics:
            self._metrics.inc_unknown_version(envelope["type"])

    async def _apply(self, envelope: dict[str, Any]) -> None:
        if self._sessions is not None:
            await self._apply_in_transaction(self._sessions, envelope)
        else:
            await self._apply_with_dedup_key(envelope)
        if self._metrics:
            self._metrics.inc_consumed(self.group, envelope["type"])

    async def _apply_in_transaction(
        self, sessions: async_sessionmaker[AsyncSession], envelope: dict[str, Any]
    ) -> None:
        async with sessions() as session:
            async with session.begin():
                inserted = await session.execute(
                    insert(processed_events)
                    .values(group_name=self.group, event_id=envelope["id"])
                    .on_conflict_do_nothing()
                    .returning(processed_events.c.event_id)
                )
                if inserted.first() is None:
                    return
                await self._handler(envelope, session)
            await self._run_after_commit(sessions, session, envelope)

    async def _run_after_commit(
        self,
        sessions: async_sessionmaker[AsyncSession],
        session: AsyncSession,
        envelope: dict[str, Any],
    ) -> None:
        """Metoda wykonuje wywołania po `COMMIT` (na przykład potwierdzenie usunięcia). Gdy któreś
        zawiedzie, znacznik
        `processed_events` jest cofany, żeby ponowne dostarczenie wykonało je jeszcze raz."""
        try:
            for callback in session.info.get(AFTER_COMMIT_KEY, []):
                await callback()
            if session.in_transaction():
                await session.commit()
        except Exception:
            async with sessions() as cleanup, cleanup.begin():
                await cleanup.execute(
                    delete(processed_events).where(
                        processed_events.c.group_name == self.group,
                        processed_events.c.event_id == envelope["id"],
                    )
                )
            raise

    async def _apply_with_dedup_key(self, envelope: dict[str, Any]) -> None:
        key = dedup_key(self._settings.environment, self.group, envelope["id"])
        previous = await self._valkey.set(
            key, DEDUP_STARTED, nx=True, ex=DEDUP_TTL_SECONDS, get=True
        )
        if previous == DEDUP_DONE:
            return
        await self._handler(envelope, None)
        await self._valkey.set(key, DEDUP_DONE, ex=DEDUP_TTL_SECONDS)

    async def _after_failure(self, stream: str, entry_id: str, raw: str, error: Exception) -> None:
        if await self._deliveries(stream, entry_id) >= self._config.max_deliveries:
            await self._dead_letter(stream, entry_id, raw, type(error).__name__)

    async def _deliveries(self, stream: str, entry_id: str) -> int:
        rows = await self._valkey.xpending_range(stream, self.group, entry_id, entry_id, 1)
        return int(rows[0]["times_delivered"]) if rows else 0

    async def _dead_letter(self, stream: str, entry_id: str, raw: str, error: str) -> None:
        minid = f"{int((time.time() - DEAD_RETENTION_SECONDS) * 1000)}-0"
        await self._valkey.xadd(
            self._dead_stream,
            {
                "envelope": raw,
                "error": error,
                "group": self.group,
                "failed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            },
            minid=minid,
            approximate=True,
        )
        await self._valkey.xack(stream, self.group, entry_id)
        if self._metrics:
            self._metrics.inc_dead(self.group)
        LOGGER.error("wpis %s grupy %s przeniesiony do strumienia martwych", entry_id, self.group)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
