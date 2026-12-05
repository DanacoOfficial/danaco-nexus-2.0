# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/src/nexus_identity/middleware.py
# Responsibility:   Implements middleware.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Warstwy pośrednie: pomiar żądań i odrzucanie kontroli stanu przekazanych przez proxy."""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from .metrics import Metrics
from .problems import problem

UNMATCHED_ROUTE = "unmatched"
PROXY_HEADERS = ("x-forwarded-for", "forwarded", "via")
HEALTH_PREFIX = "/health/"
FORBIDDEN_STATUS = 403

Next = Callable[[Request], Awaitable[Response]]


def _route_template(request: Request) -> str:
    route = request.scope.get("route")
    return getattr(route, "path", UNMATCHED_ROUTE)


def metrics_middleware(metrics: Metrics) -> Callable[[Request, Next], Awaitable[Response]]:
    async def measure(request: Request, call_next: Next) -> Response:
        started = time.perf_counter()
        metrics.in_flight.inc()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            metrics.in_flight.dec()
            route = _route_template(request)
            metrics.requests.labels(request.method, route, f"{status // 100}xx").inc()
            metrics.duration.labels(request.method, route).observe(time.perf_counter() - started)

    return measure


async def reject_proxied_health(request: Request, call_next: Next) -> Response:
    """Kontrola stanu jest tylko lokalna: żądanie z nagłówkiem proxy dostaje 403."""
    if request.url.path.startswith(HEALTH_PREFIX) and any(
        name in request.headers for name in PROXY_HEADERS
    ):
        return problem(request, FORBIDDEN_STATUS)
    return await call_next(request)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
