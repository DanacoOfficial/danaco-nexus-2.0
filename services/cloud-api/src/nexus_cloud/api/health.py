# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/health.py
# Responsibility:   Implements health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`GET /health/live` i `GET /health/ready` na porcie usługi, bez tokenu.

Zgodnie z rozstrzygnięciem „Kontrola stanu i metryki” z overview.md.
"""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from nexus_api_contracts.problems import ProblemError

from nexus_cloud import readiness
from nexus_cloud.readiness.report import ReadinessBody
from nexus_cloud.runtime import Runtime

PROXY_HEADERS = ("x-forwarded-for", "forwarded", "via")


def reject_proxied_request(request: Request) -> None:
    """Gotowość jest tylko dla pętli zwrotnej; ślad proxy oznacza żądanie z zewnątrz."""
    if any(name in request.headers for name in PROXY_HEADERS):
        raise ProblemError(
            "forbidden",
            "Ta trasa jest dostępna wyłącznie lokalnie.",
            reason="client_not_allowed",
        )


router = APIRouter(prefix="/health", dependencies=[Depends(reject_proxied_request)])


@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready", response_model=ReadinessBody, responses={503: {"model": ReadinessBody}})
async def ready(request: Request, kind: readiness.Kind = readiness.Kind.LIGHT) -> JSONResponse:
    runtime: Runtime = request.app.state.runtime
    checks = await readiness.run_checks(runtime, kind)
    status, body = readiness.build_report(runtime.settings, checks)
    return JSONResponse(body.model_dump(), status_code=status)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
