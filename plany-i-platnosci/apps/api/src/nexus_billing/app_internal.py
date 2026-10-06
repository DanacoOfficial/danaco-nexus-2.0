"""Aplikacja na porcie wewnętrznym: trasy usług `/api/billing/v1/internal/*` i `/metrics`."""

from __future__ import annotations

from fastapi import Depends, FastAPI, Request
from fastapi.responses import PlainTextResponse
from nexus_api_contracts import tokens
from sqlalchemy.ext.asyncio import AsyncEngine

from nexus_billing import metrics
from nexus_billing.app_common import create_base_app
from nexus_billing.auth.tokens import service_caller
from nexus_billing.config import Settings
from nexus_billing.health import Kind, run_checks

METRICS_CLIENTS = ["nexus-platform-service"]


def create_app(
    settings: Settings | None = None,
    *,
    engine: AsyncEngine | None = None,
    verifier: tokens.TokenVerifier | None = None,
) -> FastAPI:
    app = create_base_app("nexus-billing-internal", settings, engine=engine, verifier=verifier)

    @app.get(
        "/metrics",
        include_in_schema=False,
        dependencies=[Depends(service_caller(*METRICS_CLIENTS))],
    )
    async def prometheus(request: Request) -> PlainTextResponse:
        report = await run_checks(request.app.state.settings, request.app.state.engine, Kind.LIGHT)
        return PlainTextResponse(metrics.render(report), media_type=metrics.CONTENT_TYPE)

    return app
