# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-workspace-api/src/nexus_workspace_api/health.py
# Responsibility:   Implements health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Punkty zdrowia na porcie HTTP procesu: `/health/live` i `/health/ready` (GET i HEAD)."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from nexus_workspace_domain.readiness import Readiness

from .problems import problem_response

PROXY_HEADERS = ("x-forwarded-for", "forwarded", "via")
METHODS = ["GET", "HEAD"]


def _passed_through_proxy(request: Request) -> bool:
    return any(header in request.headers for header in PROXY_HEADERS)


def _forbidden(request: Request) -> Response:
    return problem_response(
        request,
        status=403,
        problem_type="forbidden",
        title="Brak uprawnienia do tej operacji",
        detail="Punkty zdrowia są dostępne wyłącznie lokalnie.",
    )


def build_health_router(readiness: Readiness) -> APIRouter:
    router = APIRouter(prefix="/health", include_in_schema=False)

    @router.api_route("/live", methods=METHODS)
    async def live(request: Request) -> Response:
        if _passed_through_proxy(request):
            return _forbidden(request)
        return JSONResponse({"status": "ok"})

    @router.api_route("/ready", methods=METHODS)
    async def ready(request: Request) -> Response:
        if _passed_through_proxy(request):
            return _forbidden(request)
        report = await readiness.report()
        if report.ready:
            return JSONResponse({"status": "ok"})
        return JSONResponse(
            {"status": "unavailable", "failed": list(report.failed)}, status_code=503
        )

    return router

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
