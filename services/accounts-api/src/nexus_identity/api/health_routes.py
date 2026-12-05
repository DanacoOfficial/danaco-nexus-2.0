# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/src/nexus_identity/api/health_routes.py
# Responsibility:   Implements health_routes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Punkty zdrowia: `/health/live` (bez zależności) i `/health/ready` (wynik z pamięci)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse

from ..config import Settings
from ..health import CheckKind, HealthRegistry

COMPONENT = "identity"
router = APIRouter(tags=["health"])


@router.api_route("/health/live", methods=["GET", "HEAD"])
async def live() -> JSONResponse:
    return JSONResponse({"status": "ok"})


@router.api_route("/health/ready", methods=["GET", "HEAD"])
async def ready(
    request: Request, kind: Annotated[CheckKind, Query()] = CheckKind.LIGHT
) -> JSONResponse:
    health: HealthRegistry = request.app.state.health
    settings: Settings = request.app.state.settings
    healthy = health.ready(kind)
    body = {
        "status": "ok" if healthy else "unavailable",
        "component": COMPONENT,
        "environment": settings.environment,
        "version": settings.version,
        "checks": [
            {
                "name": result.name,
                "ok": result.ok,
                "warning": False,
                "details": "ok" if result.ok else "unavailable",
            }
            for result in health.report(kind)
        ],
    }
    return JSONResponse(body, status_code=200 if healthy else 503)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
