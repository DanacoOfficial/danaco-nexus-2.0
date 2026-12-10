# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-api/src/agent_api_process/metrics.py
# Responsibility:   Implements metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Metryki procesu API agenta (``docs/architecture/agent-nexus.md``, rozdział 14, wiersze 1–9).

Etykiety nie niosą danych konta ani adresów: trasa to szablon ścieżki (``/runs/{run_id}``),
a żądanie bez dopasowanej trasy ma etykietę ``unmatched``.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram
from starlette.types import ASGIApp, Message, Receive, Scope, Send

PREFIX = "nexus_agent"
PROCESS = "api"
#: Stała zawiera kubełki czasu żądania ze standardu ``docs/adr/0012-observability.md``.
DURATION_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
UNMATCHED_ROUTE = "unmatched"
SERVER_ERROR_STATUS = 500
#: Stała wymienia typy problemów RFC 9457, które liczą się jako odmowa dostępu.
AUTH_PROBLEMS = frozenset({"authentication-required", "forbidden"})


@dataclass(frozen=True)
class ApiMetrics:
    """Klasa przechowuje rejestr i metryki procesu API; jeden rejestr na proces."""

    registry: CollectorRegistry
    requests: Counter
    duration: Histogram
    in_flight: Gauge
    dependency_up: Gauge
    auth_failures: Counter
    premium_denied: Counter
    db_pool: Gauge
    streams: Gauge

    @classmethod
    def create(cls, version: str, commit: str = "", env: str = "") -> ApiMetrics:
        registry = CollectorRegistry()
        Gauge(
            f"{PREFIX}_build_info",
            "Wersja, rewizja i środowisko procesu",
            ["version", "commit", "env", "process"],
            registry=registry,
        ).labels(version=version, commit=commit, env=env, process=PROCESS).set(1)
        return cls(
            registry=registry,
            requests=Counter(
                f"{PREFIX}_http_requests_total",
                "Żądania HTTP",
                ["method", "route", "status_class"],
                registry=registry,
            ),
            duration=Histogram(
                f"{PREFIX}_http_request_duration_seconds",
                "Czas obsługi żądania HTTP",
                ["method", "route"],
                buckets=DURATION_BUCKETS,
                registry=registry,
            ),
            in_flight=Gauge(
                f"{PREFIX}_http_requests_in_flight", "Żądania w toku", registry=registry
            ),
            dependency_up=Gauge(
                f"{PREFIX}_dependency_up",
                "Stan zależności (1 działa)",
                ["dependency"],
                registry=registry,
            ),
            auth_failures=Counter(
                f"{PREFIX}_auth_failures_total",
                "Odmowy uwierzytelnienia i uprawnień",
                ["reason"],
                registry=registry,
            ),
            premium_denied=Counter(
                f"{PREFIX}_premium_denied_total",
                "Odmowy z braku uprawnienia Premium",
                ["service"],
                registry=registry,
            ),
            db_pool=Gauge(
                f"{PREFIX}_db_pool_connections",
                "Połączenia puli bazy według stanu",
                ["state"],
                registry=registry,
            ),
            streams=Gauge(
                f"{PREFIX}_stream_connections",
                "Otwarte strumienie zdarzeń",
                ["kind"],
                registry=registry,
            ),
        )

    def observe_request(self, method: str, route: str, status: int, seconds: float) -> None:
        self.requests.labels(method=method, route=route, status_class=f"{status // 100}xx").inc()
        self.duration.labels(method=method, route=route).observe(seconds)

    def record_problem(self, code: str, reason: str) -> None:
        """Funkcja liczy odmowę dostępu z problemu RFC 9457; inne problemy nie są liczone."""
        if code in AUTH_PROBLEMS:
            self.auth_failures.labels(reason=reason or code).inc()

    def refresh_pool(self, pool: Any) -> None:
        """Funkcja odczytuje stan puli SQLAlchemy; pula bez liczników (SQLite) zostaje pominięta."""
        checked_out = getattr(pool, "checkedout", None)
        checked_in = getattr(pool, "checkedin", None)
        if callable(checked_out) and callable(checked_in):
            self.db_pool.labels(state="in_use").set(checked_out())
            self.db_pool.labels(state="idle").set(checked_in())


def _route(scope: Scope) -> str:
    route = scope.get("route")
    return str(
        getattr(route, "path_format", None) or getattr(route, "path", None) or UNMATCHED_ROUTE
    )


def _event_stream(message: Message) -> bool:
    headers = dict(message.get("headers") or [])
    return bytes(headers.get(b"content-type", b"")).startswith(b"text/event-stream")


class HttpMetricsMiddleware:
    """Warstwa ASGI liczy żądania, ich czas i żądania w toku; trasa pochodzi z dopasowania.

    Odpowiedź ``text/event-stream`` liczy się też jako otwarty strumień SSE do jej zakończenia.
    """

    def __init__(self, app: ASGIApp, metrics: ApiMetrics) -> None:
        self._app = app
        self._metrics = metrics

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        started = time.perf_counter()
        status = SERVER_ERROR_STATUS
        stream = False

        async def capture(message: Message) -> None:
            nonlocal status, stream
            if message["type"] == "http.response.start":
                status = message["status"]
                if _event_stream(message):
                    stream = True
                    self._metrics.streams.labels(kind="sse").inc()
            await send(message)

        self._metrics.in_flight.inc()
        try:
            await self._app(scope, receive, capture)
        finally:
            self._metrics.in_flight.dec()
            if stream:
                self._metrics.streams.labels(kind="sse").dec()
            self._metrics.observe_request(
                scope["method"], _route(scope), status, time.perf_counter() - started
            )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
