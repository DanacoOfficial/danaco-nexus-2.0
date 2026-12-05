# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/app_public.py
# Responsibility:   Implements app_public.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Aplikacja na porcie HTTP: trasy klienta `/api/billing/v1/*` i `/health/*`.

Trasy usług (`/api/billing/v1/internal/*`, `/metrics`) działają wyłącznie w `app_internal`.
"""

from __future__ import annotations

from fastapi import FastAPI
from nexus_api_contracts import tokens
from sqlalchemy.ext.asyncio import AsyncEngine

from nexus_billing.app_common import create_base_app
from nexus_billing.catalog import api as catalog_api
from nexus_billing.catalog.price_check import PriceLister
from nexus_billing.catalog.service import CatalogService, build_service
from nexus_billing.config import Settings
from nexus_billing.stripe.client import StripeClient


def create_app(
    settings: Settings | None = None,
    *,
    engine: AsyncEngine | None = None,
    verifier: tokens.TokenVerifier | None = None,
    catalog: CatalogService | None = None,
    price_lister: PriceLister | None = None,
    stripe: StripeClient | None = None,
) -> FastAPI:
    """`catalog` pozwala współdzielić pamięć podręczną cen między aplikacjami jednego procesu.

    Bez niego cennik powstaje z `settings.catalog_directory`, a ceny Stripe czyta `price_lister`;
    bez źródła cen plany płatne są niesprzedawalne.
    """
    resolved = settings or Settings.from_environment()
    service = catalog or build_service(resolved, price_lister)
    app = create_base_app(
        "nexus-billing",
        resolved,
        engine=engine,
        verifier=verifier,
        extra_heavy_checks=(service.check_prices,),
        stripe=stripe,
    )
    app.state.catalog = service
    app.include_router(catalog_api.router)
    return app

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
