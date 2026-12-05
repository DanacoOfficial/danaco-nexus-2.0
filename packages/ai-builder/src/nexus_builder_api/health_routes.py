# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/health_routes.py
# Responsibility:   Implements health_routes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Punkty zdrowia procesu: `/health/live` (bez zależności) i `/health/ready` (wynik z pamięci)."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from nexus_builder_domain.health import HealthRegistry

router = APIRouter(tags=["health"])


@router.api_route("/health/live", methods=["GET", "HEAD"])
async def live() -> JSONResponse:
    return JSONResponse({"status": "ok"})


@router.api_route("/health/ready", methods=["GET", "HEAD"])
async def ready(request: Request) -> JSONResponse:
    health: HealthRegistry = request.app.state.health
    if health.ready:
        return JSONResponse({"status": "ok"})
    return JSONResponse({"status": "unavailable", "failed": sorted(health.failed)}, status_code=503)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
