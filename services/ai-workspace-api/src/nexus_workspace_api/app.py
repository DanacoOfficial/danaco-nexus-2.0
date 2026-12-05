# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-workspace-api/src/nexus_workspace_api/app.py
# Responsibility:   Implements app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Fabryka aplikacji FastAPI procesu workspace-api."""

from __future__ import annotations

from fastapi import FastAPI
from nexus_workspace_domain.checks import database_check
from nexus_workspace_domain.readiness import Readiness
from nexus_workspace_domain.settings import Settings

from .health import build_health_router
from .metrics import Metrics


def create_readiness(settings: Settings, metrics: Metrics) -> Readiness:
    return Readiness(
        {"database": database_check(settings.database_url, settings.check_timeout_seconds)},
        cache_seconds=settings.ready_cache_seconds,
        timeout_seconds=settings.check_timeout_seconds,
        observer=metrics.observe_dependency,
    )


def create_app(metrics: Metrics, readiness: Readiness) -> FastAPI:
    app = FastAPI(title="Nexus AI Workspace", docs_url=None, redoc_url=None, openapi_url=None)
    metrics.install(app)
    app.include_router(build_health_router(readiness))
    return app

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
