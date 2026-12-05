# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/app_common.py
# Responsibility:   Implements app_common.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wspólny szkielet trzech aplikacji: ustawienia, silnik bazy, weryfikator tokenów, `/health/*`."""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse
from nexus_api_contracts import tokens
from sqlalchemy.ext.asyncio import AsyncEngine

from nexus_billing import db
from nexus_billing.auth.tokens import build_verifier
from nexus_billing.config import Settings
from nexus_billing.health import Check, Kind, run_checks
from nexus_billing.problems import install_error_handlers, install_request_id
from nexus_billing.stripe.client import StripeClient


def create_base_app(
    title: str,
    settings: Settings | None = None,
    *,
    engine: AsyncEngine | None = None,
    verifier: tokens.TokenVerifier | None = None,
    extra_heavy_checks: Sequence[Check] = (),
    stripe: StripeClient | None = None,
) -> FastAPI:
    """Funkcja tworzy aplikację z identyfikatorem żądania, błędami problem+json i trasami
    `/health/*`.

    Silnik i weryfikator można podać z zewnątrz (testy, procesy współdzielące połączenia);
    inaczej powstają z ustawień przy starcie i są zamykane przy zatrzymaniu.
    `extra_heavy_checks` to kontrole gotowości składnika wykonywane tylko w trybie ciężkim.
    Klient Stripe jest opcjonalny: trasy, które go wymagają, odpowiadają 503, gdy proces go nie
    dostał.
    """
    resolved = settings or Settings.from_environment()
    owned_engine = engine is None

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if owned_engine:
            app.state.engine = db.create_engine(resolved)
        yield
        if owned_engine:
            await app.state.engine.dispose()

    app = FastAPI(title=title, version=resolved.version, lifespan=lifespan)
    app.state.settings = resolved
    if engine is not None:
        app.state.engine = engine
    app.state.verifier = verifier or build_verifier(resolved)
    app.state.stripe = stripe
    install_request_id(app)
    install_error_handlers(app)
    _install_health(app, tuple(extra_heavy_checks))
    return app


def _install_health(app: FastAPI, extra_heavy: tuple[Check, ...]) -> None:
    @app.get("/health/live", include_in_schema=False)
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready", include_in_schema=False)
    async def ready(request: Request, kind: Annotated[Kind, Query()] = Kind.LIGHT) -> JSONResponse:
        report = await run_checks(
            request.app.state.settings, request.app.state.engine, kind, extra_heavy
        )
        return JSONResponse(report, status_code=200 if report["status"] == "ok" else 503)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
