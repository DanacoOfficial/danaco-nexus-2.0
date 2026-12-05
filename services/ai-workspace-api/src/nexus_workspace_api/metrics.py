# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-workspace-api/src/nexus_workspace_api/metrics.py
# Responsibility:   Implements metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Metryki Prometheus procesu API: licznik i histogram żądań oraz stan zależności."""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

REQUEST_LABELS = ("route", "method", "status_class")


class Metrics:
    def __init__(self) -> None:
        self.registry = CollectorRegistry()
        self.requests = Counter(
            "nexus_workspace_http_requests_total",
            "Liczba żądań HTTP",
            REQUEST_LABELS,
            registry=self.registry,
        )
        self.duration = Histogram(
            "nexus_workspace_http_request_duration_seconds",
            "Czas obsługi żądania HTTP",
            ("route", "method"),
            registry=self.registry,
        )
        self.dependency_up = Gauge(
            "nexus_workspace_dependency_up",
            "Wynik ostatniej kontroli zależności z /health/ready",
            ("dependency",),
            registry=self.registry,
        )

    def observe_dependency(self, name: str, ok: bool) -> None:
        self.dependency_up.labels(dependency=name).set(1 if ok else 0)

    def asgi_app(self) -> FastAPI:
        """Funkcja tworzy aplikację serwowaną na porcie wewnętrznym; udostępnia wyłącznie
        `/metrics`."""
        app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

        @app.get("/metrics")
        async def scrape() -> Response:
            return Response(generate_latest(self.registry), media_type=CONTENT_TYPE_LATEST)

        return app

    def install(self, app: FastAPI) -> None:
        @app.middleware("http")
        async def measure(
            request: Request, call_next: Callable[[Request], Awaitable[Response]]
        ) -> Response:
            started = time.perf_counter()
            response = await call_next(request)
            route = getattr(request.scope.get("route"), "path", "unmatched")
            self.requests.labels(
                route=route, method=request.method, status_class=f"{response.status_code // 100}xx"
            ).inc()
            self.duration.labels(route=route, method=request.method).observe(
                time.perf_counter() - started
            )
            return response

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
