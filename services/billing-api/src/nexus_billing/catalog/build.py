# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/catalog/build.py
# Responsibility:   Implements build.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Budowa plików cennika: `dist/catalog/pricing.json` dla witryny i
`stripe-prices.<środowisko>.json`."""

from __future__ import annotations

import copy
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from nexus_billing.catalog.pricing import PERIODS, PRICING_FILE, PricingCatalog, PricingError
from nexus_billing.catalog.validation import read_schema, validate_document
from nexus_billing.config import ENVIRONMENTS
from nexus_billing.entitlements.catalog import Tier, load_catalog

TAX_BEHAVIOR = "exclusive"


def build_document(document: Mapping[str, Any], tiers: Mapping[str, Tier]) -> dict[str, Any]:
    """Funkcja zwraca dokument dla witryny: źródło plus `plany[].limity` wyłącznie z `tiers.yaml`,
    bez kredytów."""
    compiled = copy.deepcopy(dict(document))
    for plan in compiled["plans"]:
        plan["limits"] = dict(sorted(tiers[plan["code"]].limits.items()))
    return compiled


def write_json(path: Path, document: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_pricing_file(source_directory: Path, document: Mapping[str, Any], output: Path) -> Path:
    """Zapisuje `<output>/pricing.json` po sprawdzeniu go schematem pliku zbudowanego."""
    features, tiers = load_catalog()
    compiled = build_document(document, tiers)
    errors = validate_document(
        compiled, read_schema(source_directory), tiers, features, source=False
    )
    if errors:
        raise PricingError("; ".join(errors))
    target = output / PRICING_FILE
    write_json(target, compiled)
    return target


def stripe_prices_document(catalog: PricingCatalog, environment: str) -> dict[str, Any]:
    """Ceny, które muszą istnieć w Stripe: po dwie (miesiąc, rok) na każdy plan płatny."""
    if environment not in ENVIRONMENTS:
        raise PricingError(f"środowisko musi być jednym z: {', '.join(ENVIRONMENTS)}")
    prices = [
        {
            "plan": plan.code,
            "period": period,
            "lookup_key": plan.lookup_keys[period],
            "unit_amount": plan.price_minor(period),
            "currency": catalog.currency.lower(),
            "interval": period,
            "tax_behavior": TAX_BEHAVIOR,
        }
        for plan in catalog.plans
        if plan.paid
        for period in PERIODS
    ]
    return {
        "environment": environment,
        "catalog_version": catalog.version,
        "vat_rate": catalog.vat_rate,
        "prices": prices,
    }


def write_stripe_prices(catalog: PricingCatalog, environment: str, output: Path) -> Path:
    target = output / f"stripe-prices.{environment}.json"
    write_json(target, stripe_prices_document(catalog, environment))
    return target

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
