# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/app.py
# Responsibility:   Implements app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Aplikacje FastAPI: API na porcie 9290 (`/api/cloud/v1/*`, `/health/*`) i aplikacja
wewnętrzna na porcie 9291 (`/api/cloud/v1/internal/*`, `/metrics`), współdzielące zasoby procesu."""

from collections.abc import Sequence

from fastapi import APIRouter, FastAPI

from nexus_cloud import ports
from nexus_cloud.api import (
    archive,
    devices,
    favorites,
    files,
    health,
    me,
    premium_extension_events,
    quota,
    shares,
    sync_info,
    thumbnails,
    trash,
    uploads,
    versions,
)
from nexus_cloud.errors import install_error_handlers
from nexus_cloud.http_metrics import HttpMetricsMiddleware
from nexus_cloud.internal import metrics as metrics_routes
from nexus_cloud.internal import nextcloud_events, search_documents, service_files
from nexus_cloud.request_context import RequestIdMiddleware
from nexus_cloud.runtime import Runtime

INTERNAL_PREFIX = f"{ports.API_PREFIX}/internal"


def _new_app(runtime: Runtime, title: str) -> FastAPI:
    """Bez `/docs` i `/openapi.json`: opis kontraktu powstaje w pliku, a trasy spoza kontraktu
    odpowiadają 404."""
    app = FastAPI(
        title=title,
        version=runtime.settings.version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.runtime = runtime
    app.state.token_verifier = runtime.verifier
    install_error_handlers(app)
    app.add_middleware(HttpMetricsMiddleware, metrics=runtime.metrics)
    app.add_middleware(RequestIdMiddleware)
    return app


def create_api_app(runtime: Runtime, routers: Sequence[APIRouter] = ()) -> FastAPI:
    app = _new_app(runtime, "Nexus Cloud API")
    app.include_router(health.router)
    app.include_router(me.router, prefix=ports.API_PREFIX)
    app.include_router(files.router, prefix=ports.API_PREFIX)
    app.include_router(uploads.router, prefix=ports.API_PREFIX)
    app.include_router(trash.router, prefix=ports.API_PREFIX)
    app.include_router(favorites.router, prefix=ports.API_PREFIX)
    app.include_router(versions.router, prefix=ports.API_PREFIX)
    app.include_router(shares.router, prefix=ports.API_PREFIX)
    app.include_router(premium_extension_events.router, prefix=ports.API_PREFIX)
    app.include_router(devices.router, prefix=ports.API_PREFIX)
    app.include_router(sync_info.router, prefix=ports.API_PREFIX)
    app.include_router(quota.router, prefix=ports.API_PREFIX)
    app.include_router(thumbnails.router, prefix=ports.API_PREFIX)
    app.include_router(archive.router, prefix=ports.API_PREFIX)
    for router in routers:
        app.include_router(router, prefix=ports.API_PREFIX)
    return app


def create_internal_app(runtime: Runtime, routers: Sequence[APIRouter] = ()) -> FastAPI:
    app = _new_app(runtime, "Nexus Cloud API (wewnętrzne)")
    app.include_router(metrics_routes.router)
    app.include_router(service_files.router, prefix=INTERNAL_PREFIX)
    app.include_router(nextcloud_events.router, prefix=INTERNAL_PREFIX)
    app.include_router(search_documents.router, prefix=INTERNAL_PREFIX)
    for router in routers:
        app.include_router(router, prefix=INTERNAL_PREFIX)
    return app


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
