# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/catalog/service.py
# Responsibility:   Implements service.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Katalog w działającej usłudze: cennik, odczyt cen Stripe z pamięcią podręczną i kontrola gotowości."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable, Mapping
from typing import Any

from nexus_api_contracts.problems import ProblemError
from sqlalchemy.ext.asyncio import AsyncEngine

from nexus_billing.catalog.build import build_document
from nexus_billing.catalog.loading import load_pricing
from nexus_billing.catalog.price_check import (
    PriceLister,
    PriceVerification,
    lookup_keys,
    unverified,
    verify_prices,
)
from nexus_billing.catalog.pricing import PricingCatalog, PricingError
from nexus_billing.config import ConfigError, Settings
from nexus_billing.entitlements.catalog import Tier, load_tiers
from nexus_billing.health import CheckResult

logger = logging.getLogger("nexus_billing.catalog")

VERIFICATION_TTL_S = 300.0
FAILURE_TTL_S = 30.0


class CatalogService:
    """Trzyma cennik i wynik porównania z cenami Stripe; odświeża go po upływie `ttl_s`."""

    def __init__(
        self,
        catalog: PricingCatalog,
        document: Mapping[str, Any],
        tiers: Mapping[str, Tier],
        lister: PriceLister | None,
        *,
        ttl_s: float = VERIFICATION_TTL_S,
        failure_ttl_s: float = FAILURE_TTL_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.catalog = catalog
        self.compiled = build_document(document, tiers)
        self._lister = lister
        self._ttl_s = ttl_s
        self._failure_ttl_s = failure_ttl_s
        self._clock = clock
        self._lock = asyncio.Lock()
        self._verification = unverified(catalog)
        self._valid_until = float("-inf")

    async def verification(self) -> PriceVerification:
        async with self._lock:
            if self._lister is not None and self._clock() >= self._valid_until:
                await self._refresh(self._lister)
            return self._verification

    async def _refresh(self, lister: PriceLister) -> None:
        try:
            prices = await lister.list_prices(lookup_keys(self.catalog))
        except ProblemError:
            logger.warning("Nie udało się odczytać cen Stripe; plany płatne są niesprzedawalne.")
            self._verification = unverified(self.catalog)
            self._valid_until = self._clock() + self._failure_ttl_s
            return
        self._verification = verify_prices(self.catalog, prices)
        self._valid_until = self._clock() + self._ttl_s
        if not self._verification.ok:
            logger.warning(
                "Ceny Stripe niezgodne z cennikiem: %s", self._verification.failing_plans()
            )

    async def check_prices(self, settings: Settings, engine: AsyncEngine) -> CheckResult:
        """Kontrola gotowości `prices`: błąd, gdy któraś cena Stripe różni się od cennika."""
        verification = await self.verification()
        if verification.ok:
            return CheckResult("prices", True)
        plans = ", ".join(verification.failing_plans())
        return CheckResult("prices", False, details=f"Ceny Stripe niezgodne z cennikiem: {plans}.")

    async def mismatch_count(self) -> int:
        return len((await self.verification()).mismatches)


def build_service(settings: Settings, lister: PriceLister | None) -> CatalogService:
    try:
        document, catalog = load_pricing(settings.catalog_directory)
    except PricingError as error:
        raise ConfigError(f"Cennik jest niepoprawny: {error}") from error
    return CatalogService(catalog, document, load_tiers(), lister)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
