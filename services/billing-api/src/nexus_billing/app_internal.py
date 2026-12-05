# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/app_internal.py
# Responsibility:   Implements app_internal.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Aplikacja na porcie wewnętrznym: trasy usług `/api/billing/v1/internal/*` i `/metrics`."""

from __future__ import annotations

from fastapi import Depends, FastAPI, Request
from fastapi.responses import PlainTextResponse
from nexus_api_contracts import tokens
from sqlalchemy.ext.asyncio import AsyncEngine

from nexus_billing import metrics
from nexus_billing.app_common import create_base_app
from nexus_billing.auth.tokens import service_caller
from nexus_billing.catalog.service import CatalogService
from nexus_billing.config import Settings
from nexus_billing.health import Kind, run_checks
from nexus_billing.migration_import.routes import router as import_router
from nexus_billing.stripe.client import StripeClient

METRICS_CLIENTS = ["nexus-platform-service"]


def create_app(
    settings: Settings | None = None,
    *,
    engine: AsyncEngine | None = None,
    verifier: tokens.TokenVerifier | None = None,
    catalog: CatalogService | None = None,
    stripe: StripeClient | None = None,
) -> FastAPI:
    app = create_base_app(
        "nexus-billing-internal", settings, engine=engine, verifier=verifier, stripe=stripe
    )
    app.include_router(import_router)

    @app.get(
        "/metrics",
        include_in_schema=False,
        dependencies=[Depends(service_caller(*METRICS_CLIENTS))],
    )
    async def prometheus(request: Request) -> PlainTextResponse:
        report = await run_checks(request.app.state.settings, request.app.state.engine, Kind.LIGHT)
        mismatches = await catalog.mismatch_count() if catalog else None
        text = metrics.render(report, price_mismatches=mismatches)
        return PlainTextResponse(text, media_type=metrics.CONTENT_TYPE)

    return app

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
