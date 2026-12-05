# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/catalog/price_check.py
# Responsibility:   Implements price_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zgodność cen ze Stripe: plan, którego cena różni się od cennika, jest niesprzedawalny."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from nexus_billing.catalog.pricing import PERIODS, PlanPricing, PricingCatalog

EXPECTED_TAX_BEHAVIOR = "exclusive"
REASON_MISSING = "missing"
REASON_AMOUNT = "amount"
REASON_CURRENCY = "currency"
REASON_INTERVAL = "interval"
REASON_TAX_BEHAVIOR = "tax_behavior"
REASON_UNVERIFIED = "unverified"


class PriceLister(Protocol):
    """Metoda zwraca aktywne ceny Stripe wskazane kluczami wyszukiwania
    (`StripeClient.list_prices`)."""

    async def list_prices(self, lookup_keys: Sequence[str]) -> list[dict[str, Any]]: ...


@dataclass(frozen=True)
class PriceMismatch:
    plan: str
    period: str
    reason: str


@dataclass(frozen=True)
class PriceVerification:
    """Klasa przechowuje wynik sprawdzenia: niezgodności, sprzedawalność planów i identyfikatory
    zgodnych cen."""

    mismatches: tuple[PriceMismatch, ...]
    sellable: Mapping[str, bool]
    price_ids: Mapping[str, Mapping[str, str]]

    @property
    def ok(self) -> bool:
        return not self.mismatches

    def failing_plans(self) -> tuple[str, ...]:
        return tuple(sorted({mismatch.plan for mismatch in self.mismatches}))


def lookup_keys(catalog: PricingCatalog) -> list[str]:
    return [key for plan in catalog.plans for key in plan.lookup_keys.values()]


def unverified(catalog: PricingCatalog) -> PriceVerification:
    """Stan przed pierwszym udanym odczytem Stripe: żaden plan płatny nie jest sprzedawalny."""
    mismatches = tuple(
        PriceMismatch(plan.code, period, REASON_UNVERIFIED)
        for plan in catalog.plans
        if plan.paid
        for period in PERIODS
    )
    return _result(catalog, mismatches, {})


def verify_prices(
    catalog: PricingCatalog, stripe_prices: Sequence[Mapping[str, Any]]
) -> PriceVerification:
    by_key = {
        price.get("lookup_key"): price for price in stripe_prices if price.get("active", True)
    }
    mismatches: list[PriceMismatch] = []
    price_ids: dict[str, dict[str, str]] = {}
    for plan in catalog.plans:
        for period, key in plan.lookup_keys.items():
            reason = _mismatch_reason(catalog, plan, period, by_key.get(key))
            if reason:
                mismatches.append(PriceMismatch(plan.code, period, reason))
            else:
                price_ids.setdefault(plan.code, {})[period] = str(by_key[key]["id"])
    return _result(catalog, tuple(mismatches), price_ids)


def _mismatch_reason(
    catalog: PricingCatalog, plan: PlanPricing, period: str, price: Mapping[str, Any] | None
) -> str:
    if price is None:
        return REASON_MISSING
    recurring = price.get("recurring") or {}
    checks = (
        (price.get("unit_amount") != plan.price_minor(period), REASON_AMOUNT),
        (str(price.get("currency", "")).lower() != catalog.currency.lower(), REASON_CURRENCY),
        (
            recurring.get("interval") != period or recurring.get("interval_count", 1) != 1,
            REASON_INTERVAL,
        ),
        (price.get("tax_behavior") != EXPECTED_TAX_BEHAVIOR, REASON_TAX_BEHAVIOR),
    )
    return next((reason for failed, reason in checks if failed), "")


def _result(
    catalog: PricingCatalog,
    mismatches: tuple[PriceMismatch, ...],
    price_ids: Mapping[str, Mapping[str, str]],
) -> PriceVerification:
    failing = {mismatch.plan for mismatch in mismatches}
    sellable = {plan.code: plan.code not in failing for plan in catalog.plans}
    return PriceVerification(mismatches, sellable, price_ids)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
