# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/factory.py
# Responsibility:   Implements factory.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Aplikacje HTTP procesów: publiczna (port HTTP) i wewnętrzna (metryki i trasy `internal`)."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import FastAPI
from nexus_builder_domain.health import HealthRegistry
from nexus_builder_domain.metrics import Metrics
from nexus_builder_domain.settings import Role, Settings

from . import health_routes, metrics_routes
from .metrics_middleware import metrics_middleware
from .problems import install_problem_handlers

API_PREFIX = "/api/builder/v1"


@dataclass(frozen=True)
class Listener:
    app: FastAPI
    port: int


def _base_app(title: str, health: HealthRegistry, metrics: Metrics) -> FastAPI:
    app = FastAPI(title=title, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.health = health
    app.state.metrics = metrics
    app.middleware("http")(metrics_middleware(metrics))
    install_problem_handlers(app)
    app.include_router(health_routes.router, include_in_schema=False)
    return app


def create_public_app(health: HealthRegistry, metrics: Metrics) -> FastAPI:
    return _base_app("Nexus Builder", health, metrics)


def create_internal_app(health: HealthRegistry, metrics: Metrics) -> FastAPI:
    app = _base_app("Nexus Builder: trasy wewnętrzne", health, metrics)
    app.include_router(metrics_routes.router, include_in_schema=False)
    return app


def create_listeners(
    settings: Settings, health: HealthRegistry, metrics: Metrics
) -> list[Listener]:
    """API i hosting mają port HTTP oraz wewnętrzny; proces roboczy tylko port metryk."""
    listeners = [Listener(create_internal_app(health, metrics), settings.metrics_port)]
    if settings.role is not Role.WORKER and settings.http_port is not None:
        listeners.insert(0, Listener(create_public_app(health, metrics), settings.http_port))
    return listeners

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
