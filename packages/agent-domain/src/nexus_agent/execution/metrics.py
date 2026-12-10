# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/execution/metrics.py
# Responsibility:   Implements metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Metryki procesu roboczego agenta (``docs/architecture/agent-nexus.md``, rozdział 14).

Wynik przebiegu i wywołania narzędzi metryki odczytują z bazy po zakończeniu przebiegu
(``Run``, ``ToolCall``), więc liczą dokładnie to, co widzi użytkownik, bez zmian w module
przebiegu (``engine.runner``).
Etykiety nie niosą danych konta ani identyfikatorów przebiegów.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime

from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    start_http_server,
)
from sqlalchemy import select

from nexus_agent.db import Conversation, Database, Run, ToolCall

logger = logging.getLogger("nexus_agent.execution.metrics")

PREFIX = "nexus_agent"
PROCESS = "worker"
LISTEN_HOST = "127.0.0.1"
KIND = "agent_run"
#: Stała zawiera kubełki czasu przebiegu z tabeli metryk (wiersz 16).
RUN_BUCKETS = (1, 5, 15, 60, 300, 900, 3600, 14400, 86400)
#: Stała zawiera kubełki czasu startu przebiegu z tabeli metryk (wiersz 18).
START_BUCKETS = (0.1, 0.25, 0.5, 1, 2, 5)
TOOL_BUCKETS = (0.1, 0.5, 1, 5, 15, 60, 300, 900)
#: Słownik odwzorowuje stan przebiegu w bazie na stan z tabeli metryk (wiersze 10 i 15).
RUN_STATUS = {"done": "completed", "failed": "failed", "cancelled": "cancelled"}
JOB_STATUS = {"done": "succeeded", "failed": "failed", "cancelled": "cancelled"}


@dataclass(frozen=True)
class WorkerMetrics:
    """Klasa przechowuje rejestr i metryki procesu roboczego; jeden rejestr na proces."""

    registry: CollectorRegistry
    dependency_up: Gauge
    workers: Gauge
    jobs_active: Gauge
    jobs: Counter
    job_duration: Histogram
    runs: Counter
    run_duration: Histogram
    start: Histogram
    tool_calls: Counter
    tool_duration: Histogram

    @classmethod
    def create(cls, version: str, commit: str = "", env: str = "") -> WorkerMetrics:
        registry = CollectorRegistry()
        Gauge(
            f"{PREFIX}_build_info",
            "Wersja, rewizja i środowisko procesu",
            ["version", "commit", "env", "process"],
            registry=registry,
        ).labels(version=version, commit=commit, env=env, process=PROCESS).set(1)

        def counter(name: str, text: str, labels: list[str]) -> Counter:
            return Counter(f"{PREFIX}_{name}", text, labels, registry=registry)

        def histogram(
            name: str, text: str, labels: list[str], buckets: tuple[float, ...]
        ) -> Histogram:
            return Histogram(
                f"{PREFIX}_{name}", text, labels, buckets=buckets, registry=registry
            )

        return cls(
            registry=registry,
            dependency_up=Gauge(
                f"{PREFIX}_dependency_up",
                "Stan zależności (1 działa)",
                ["dependency"],
                registry=registry,
            ),
            workers=Gauge(
                f"{PREFIX}_workers",
                "Miejsca na przebiegi procesu",
                ["state"],
                registry=registry,
            ),
            jobs_active=Gauge(
                f"{PREFIX}_jobs_active",
                "Trwające zadania",
                ["kind", "state"],
                registry=registry,
            ),
            jobs=counter(
                "jobs_total",
                "Zakończone zadania",
                ["kind", "job_type", "source_service", "status"],
            ),
            job_duration=histogram(
                "job_duration_seconds",
                "Czas zadania",
                ["kind", "job_type"],
                RUN_BUCKETS,
            ),
            runs=counter(
                "runs_total",
                "Zakończone przebiegi",
                ["mode", "source_app", "service", "status", "end_reason"],
            ),
            run_duration=histogram(
                "run_duration_seconds",
                "Czas przebiegu",
                ["mode", "service"],
                RUN_BUCKETS,
            ),
            start=histogram(
                "start_seconds", "Czas od przyjęcia do startu", ["kind"], START_BUCKETS
            ),
            tool_calls=counter(
                "tool_calls_total", "Wywołania narzędzi", ["tool", "status"]
            ),
            tool_duration=histogram(
                "tool_call_duration_seconds",
                "Czas wywołania narzędzia",
                ["tool"],
                TOOL_BUCKETS,
            ),
        )

    def set_capacity(self, capacity: int, busy: int) -> None:
        self.workers.labels(state="capacity").set(capacity)
        self.workers.labels(state="busy").set(busy)
        self.jobs_active.labels(kind=KIND, state="running").set(busy)

    async def record_run(self, database: Database, run_id: uuid.UUID) -> None:
        """Funkcja liczy zakończony przebieg i jego wywołania narzędzi; przebieg w toku pomija."""
        async with database.session() as session:
            run = await session.get(Run, run_id)
            if run is None or run.status not in RUN_STATUS:
                return
            conversation = await session.get(Conversation, run.conversation_id)
            calls = (
                await session.scalars(select(ToolCall).where(ToolCall.run_id == run_id))
            ).all()
        meta = (conversation.meta if conversation is not None else None) or {}
        mode = str(meta.get("mode") or "chat")
        source_app = str(meta.get("source_app") or "agent")
        status = "limit" if run.end_reason == "kredyty" else RUN_STATUS[run.status]
        self.runs.labels(
            mode=mode,
            source_app=source_app,
            service="agent",
            status=status,
            end_reason=run.end_reason or "",
        ).inc()
        self.jobs.labels(
            kind=KIND,
            job_type=mode,
            source_service=source_app,
            status=JOB_STATUS[run.status],
        ).inc()
        if run.started_at is not None:
            self.start.labels(kind=KIND).observe(
                _seconds(run.created_at, run.started_at)
            )
            if run.finished_at is not None:
                elapsed = _seconds(run.started_at, run.finished_at)
                self.run_duration.labels(mode=mode, service="agent").observe(elapsed)
                self.job_duration.labels(kind=KIND, job_type=mode).observe(elapsed)
        for call in calls:
            self.tool_calls.labels(tool=call.name, status=call.status).inc()
            self.tool_duration.labels(tool=call.name).observe(
                max(0, call.duration_ms) / 1000
            )


def _seconds(start: datetime, end: datetime) -> float:
    return max(0.0, (end - start).total_seconds())


def serve(metrics: WorkerMetrics, port: int) -> bool:
    """Funkcja uruchamia nasłuch ``/metrics`` w wątku tła; port 0 albo zajęty kończy się ``False``."""
    if port <= 0:
        return False
    try:
        start_http_server(port, addr=LISTEN_HOST, registry=metrics.registry)
    except OSError as error:
        logger.warning("Nasłuch metryk na porcie %d niedostępny: %s", port, error)
        return False
    return True


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
