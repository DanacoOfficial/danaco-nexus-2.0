# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/src/nexus_identity/app.py
# Responsibility:   Implements app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Aplikacje HTTP procesu: publiczna (port 9210) i wewnętrzna (port 9211, metryki)."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import FastAPI

from .api import health_routes, metrics_routes
from .config import Role, Settings
from .health import HealthRegistry
from .metrics import Metrics
from .middleware import metrics_middleware, reject_proxied_health
from .problems import install_problem_handlers


@dataclass(frozen=True)
class Listener:
    app: FastAPI
    port: int


def _base_app(title: str, settings: Settings, health: HealthRegistry, metrics: Metrics) -> FastAPI:
    app = FastAPI(title=title, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.state.health = health
    app.state.metrics = metrics
    app.middleware("http")(reject_proxied_health)
    app.middleware("http")(metrics_middleware(metrics))
    install_problem_handlers(app)
    app.include_router(health_routes.router, include_in_schema=False)
    return app


def create_public_app(settings: Settings, health: HealthRegistry, metrics: Metrics) -> FastAPI:
    return _base_app("Nexus Identity", settings, health, metrics)


def create_internal_app(settings: Settings, health: HealthRegistry, metrics: Metrics) -> FastAPI:
    app = _base_app("Nexus Identity: trasy wewnętrzne", settings, health, metrics)
    app.include_router(metrics_routes.router, include_in_schema=False)
    return app


def create_listeners(
    settings: Settings, health: HealthRegistry, metrics: Metrics
) -> list[Listener]:
    """Proces API ma port publiczny i wewnętrzny; proces roboczy nie nasłuchuje."""
    if (
        settings.role is not Role.API
        or settings.http_port is None
        or settings.internal_port is None
    ):
        return []
    return [
        Listener(create_public_app(settings, health, metrics), settings.http_port),
        Listener(create_internal_app(settings, health, metrics), settings.internal_port),
    ]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
