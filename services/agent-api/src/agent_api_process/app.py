# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-api/src/agent_api_process/app.py
# Responsibility:   Implements app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Aplikacje FastAPI procesu: publiczna (trasy `nexus_agent_api` pod `/api/agent/v1`
i `/health/*`) oraz wewnętrzna z `/metrics` na osobnym porcie, dzielące zasoby procesu."""

from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI, Request, Response
from nexus_agent.account_services import AccountServices
from nexus_agent.config import Settings
from nexus_agent.db import Database
from nexus_agent.events import EventBus
from nexus_agent.storage import FileStorage
from nexus_agent_api import routing
from nexus_agent_api.access import AccessPolicy
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from agent_api_process import health
from agent_api_process.config import HostSettings
from agent_api_process.errors import install_error_handlers
from agent_api_process.metrics import ApiMetrics, HttpMetricsMiddleware
from agent_api_process.request_context import RequestIdMiddleware


@dataclass(frozen=True)
class Components:
    """Klasa przechowuje zależności tras, które proces tworzy raz przy starcie."""

    host: HostSettings
    settings: Settings
    database: Database
    events: EventBus
    services: AccountServices
    storage: FileStorage
    access: AccessPolicy
    #: Baza wiedzy (Qdrant) używana przy usuwaniu rozmowy; `None` wyłącza sprzątanie wiedzy.
    knowledge: Any = None
    #: Metryki procesu; brak oznacza rejestr utworzony dla wersji z ustawień procesu.
    metrics: ApiMetrics | None = field(default=None)


def create_app(components: Components) -> FastAPI:
    """Bez `/docs` i `/openapi.json`: kontrakt opisuje plik w `contracts/schemas/agent`."""
    app = FastAPI(
        title="Nexus Agent API",
        version=components.host.version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.components = components
    app.state.settings = components.settings
    app.state.database = components.database
    app.state.events = components.events
    app.state.account_services = components.services
    app.state.storage = components.storage
    app.state.access = components.access
    app.state.knowledge = components.knowledge
    app.state.metrics = components.metrics or ApiMetrics.create(components.host.version)
    install_error_handlers(app)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(HttpMetricsMiddleware, metrics=app.state.metrics)
    app.include_router(health.router)
    for router in routing.ROUTERS:
        app.include_router(router, prefix=routing.API_PREFIX)
    return app


def create_internal_app(components: Components, metrics: ApiMetrics) -> FastAPI:
    """Funkcja tworzy aplikację wewnętrzną portu metryk: `/metrics` w formacie Prometheus.

    Proces przekazuje te same metryki co aplikacji publicznej (`Components.metrics`), więc
    odczyt pokazuje żądania obsłużone przez API.
    """
    app = FastAPI(title="Nexus Agent API internal", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.components = components
    app.state.database = components.database

    @app.get("/metrics")
    async def metrics_endpoint(request: Request) -> Response:
        database_ready = await health.database_ready(request)
        metrics.dependency_up.labels(dependency="postgres").set(1 if database_ready else 0)
        metrics.refresh_pool(components.database.engine.pool)
        return Response(generate_latest(metrics.registry), media_type=CONTENT_TYPE_LATEST)

    return app


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
