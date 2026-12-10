# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/execution/worker.py
# Responsibility:   Implements worker.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Proces roboczy: pobiera zadania z kolejki PostgreSQL i wykonuje przebiegi agenta.

Kolejka korzysta z ``SELECT … FOR UPDATE SKIP LOCKED``, więc może działać kilka procesów
roboczych jednocześnie. Jeden proces wykonuje do ``worker_concurrency`` przebiegów naraz;
przebiegi jednej rozmowy są wykonywane kolejno.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import signal
import socket
import uuid
from collections.abc import Awaitable, Callable
from importlib import metadata

from nexus_agent.account_services import AccountServices, default_account_services
from nexus_agent.config import Settings, get_settings
from nexus_agent.db import Database
from nexus_agent.engine import incognito
from nexus_agent.engine.runner import AgentRunner
from nexus_agent.events import QUEUE_CHANNEL, EventBus
from nexus_agent.execution import metrics as worker_metrics
from nexus_agent.execution.credit_cleanup import release_sessions_without_credits
from nexus_agent.execution.queue_claim import claim_next, recover_stale_runs
from nexus_agent.logging_setup import configure_logging
from nexus_agent.sandbox import bwrap_secrets
from nexus_agent.tools import registry

logger = logging.getLogger("nexus_agent.execution.worker")

POLL_SECONDS = 1.0
RECOVER_EVERY_SECONDS = 60.0
RELEASE_SESSIONS_EVERY_SECONDS = 3600.0
INCOGNITO_CLEANUP_EVERY_SECONDS = 300.0


class Worker:
    """Metoda prowadzi pętlę pobierania zadań z ograniczeniem liczby równoległych przebiegów."""

    def __init__(
        self,
        settings: Settings,
        database: Database | None = None,
        services: AccountServices | None = None,
    ) -> None:
        self._settings = settings
        self._database = database or Database(settings.database_url)
        self._services = services or default_account_services(settings)
        self._events = EventBus(settings.redis_url)
        self._runner = AgentRunner(settings, self._database, self._events, self._services)
        self._worker_id = f"{socket.gethostname()}:{os.getpid()}"
        self._concurrency = max(1, settings.worker_concurrency)
        self._slots = asyncio.Semaphore(self._concurrency)
        self._stopping = asyncio.Event()
        self._tasks: set[asyncio.Task[None]] = set()
        self.metrics = worker_metrics.WorkerMetrics.create(
            _version(), settings.agent_commit, settings.environment
        )
        self.metrics.set_capacity(self._concurrency, 0)

    @property
    def active(self) -> int:
        """Metoda zwraca liczbę trwających przebiegów."""
        return len(self._tasks)

    def stop(self) -> None:
        """Kończy pobieranie nowych zadań (bieżące są dokańczane w czasie
        ``worker_stop_grace_s``)."""
        self._stopping.set()

    async def run(self) -> None:
        """Metoda prowadzi główną pętlę procesu roboczego."""
        await self._database.create_schema()
        worker_metrics.serve(self.metrics, self._settings.worker_metrics_port)
        asyncio.get_running_loop().run_in_executor(None, bwrap_secrets.prepare)
        await self._recover()
        self._log_ready()
        periodic = [
            asyncio.create_task(self._periodic(RECOVER_EVERY_SECONDS, self._recover)),
            asyncio.create_task(
                self._periodic(RELEASE_SESSIONS_EVERY_SECONDS, self._release_sessions)
            ),
            asyncio.create_task(
                self._periodic(INCOGNITO_CLEANUP_EVERY_SECONDS, self._cleanup_incognito)
            ),
        ]
        async with self._events.listener(QUEUE_CHANNEL) as wait:
            while not self._stopping.is_set():
                await self._claim_and_start(wait)
        for task in periodic:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        await self._drain()
        await self._events.close()
        await self._database.close()

    def _log_ready(self) -> None:
        logger.info(
            (
                "Proces roboczy %s gotowy (CLI: %s, model: %s, równoległe przebiegi: %d, "
                "narzędzia: %d: %s)"
            ),
            self._worker_id,
            self._settings.claude_bin,
            self._settings.claude_model,
            self._concurrency,
            len(registry.agent_names()),
            ", ".join(registry.agent_names()),
        )

    async def _claim_and_start(self, wait: Callable[[float], Awaitable[object]]) -> None:
        if not await self._acquire_slot():
            return
        run_id = None
        try:
            run_id = await claim_next(self._database, self._worker_id)
            self.metrics.dependency_up.labels(dependency="postgres").set(1)
        except Exception:
            self.metrics.dependency_up.labels(dependency="postgres").set(0)
            logger.exception("Błąd pobierania zadania z kolejki")
        if run_id is None:
            self._slots.release()
            await wait(POLL_SECONDS)
            return
        task = asyncio.create_task(self._execute(run_id))
        self._tasks.add(task)
        task.add_done_callback(self._finished)
        self.metrics.set_capacity(self._concurrency, len(self._tasks))

    def _finished(self, task: asyncio.Task[None]) -> None:
        self._tasks.discard(task)
        self.metrics.set_capacity(self._concurrency, len(self._tasks))

    async def _periodic(self, interval: float, action: Callable[[], Awaitable[object]]) -> None:
        """Wywołuje ``action`` co ``interval`` sekund; wyjątek trafia do dziennika i nie kończy
        pętli."""
        while not self._stopping.is_set():
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._stopping.wait(), interval)
            if self._stopping.is_set():
                return
            await self._guarded(action)

    @staticmethod
    async def _guarded(action: Callable[[], Awaitable[object]]) -> None:
        try:
            await action()
        except Exception:
            logger.exception("Błąd pracy w tle procesu roboczego")

    async def _recover(self) -> None:
        recovered = await recover_stale_runs(
            self._database, self._worker_id, self._settings.run_resume_max
        )
        if recovered:
            logger.warning(
                "Zadania przerwane awarią procesu roboczego: %d (wznowione albo zamknięte).",
                recovered,
            )

    async def _release_sessions(self) -> None:
        deleted = await release_sessions_without_credits(
            self._settings, self._database, self._services.credits
        )
        if deleted:
            logger.info("Skasowano stan pracy %d rozmów bez doładowania kredytów", deleted)

    async def _cleanup_incognito(self) -> None:
        removed = await incognito.cleanup_idle(self._settings, self._database)
        if removed:
            logger.info("Usunięto bezczynne rozmowy incognito: %d", removed)

    async def _acquire_slot(self) -> bool:
        """Czeka na wolne miejsce; ``False``, gdy w międzyczasie zażądano zatrzymania."""
        acquire = asyncio.create_task(self._slots.acquire())
        stopping = asyncio.create_task(self._stopping.wait())
        done, _ = await asyncio.wait({acquire, stopping}, return_when=asyncio.FIRST_COMPLETED)
        stopping.cancel()
        if acquire in done:
            if self._stopping.is_set():
                self._slots.release()
                return False
            return True
        acquire.cancel()
        return False

    async def _drain(self) -> None:
        """Dokańcza bieżące przebiegi; po czasie ``worker_stop_grace_s`` przerywa pozostałe."""
        if not self._tasks:
            return
        logger.info("Oczekiwanie na zakończenie %d zadań…", len(self._tasks))
        _, pending = await asyncio.wait(
            set(self._tasks), timeout=max(0, self._settings.worker_stop_grace_s)
        )
        if pending:
            logger.warning("Przerywanie %d niezakończonych zadań.", len(pending))
            self._runner.interrupt_all()
            await asyncio.gather(*pending, return_exceptions=True)

    async def _execute(self, run_id: uuid.UUID) -> None:
        try:
            logger.info(
                "Start przebiegu %s (trwające: %d/%d)", run_id, len(self._tasks), self._concurrency
            )
            await self._runner.execute(run_id)
        finally:
            self._slots.release()
            try:
                await self.metrics.record_run(self._database, run_id)
            except Exception:
                logger.exception("Błąd zapisu metryk przebiegu %s", run_id)


def _version() -> str:
    try:
        return metadata.version("nexus-agent-domain")
    except metadata.PackageNotFoundError:
        return "0.0.0"


async def main() -> None:
    """Uruchamia proces roboczy z obsługą sygnałów zakończenia."""
    settings = get_settings()
    configure_logging(settings.logs_dir, "worker")
    worker = Worker(settings)
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        with contextlib.suppress(NotImplementedError):
            loop.add_signal_handler(signum, worker.stop)
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
