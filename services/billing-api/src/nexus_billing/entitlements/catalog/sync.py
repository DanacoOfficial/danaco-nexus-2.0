# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/entitlements/catalog/sync.py
# Responsibility:   Implements sync.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odtworzenie tabel `plans` i `entitlement_features` z plików katalogu przy starcie procesu.

Plik katalogu jest jedynym źródłem liczb limitów i poziomów planów; baza je tylko kopiuje, więc
ponowne wykonanie nie zmienia wyniku. Nazwy i ceny planów zapisuje krok katalogu cen, a nie ta funkcja.
"""

from __future__ import annotations

import json
from collections.abc import Mapping

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from nexus_billing.entitlements.catalog.loader import FeatureCatalog, Tier, load_catalog

_UPSERT_PLAN = text(
    """
    INSERT INTO plans (code, credits_per_period, sellable, level, sort_order, upgrade_to,
                       limits, catalog_version, updated_at)
    VALUES (:code, :credits_per_period, :sellable, :level, :sort_order, :upgrade_to,
            CAST(:limits AS jsonb), :catalog_version, now())
    ON CONFLICT (code) DO UPDATE SET
        credits_per_period = EXCLUDED.credits_per_period,
        sellable = EXCLUDED.sellable,
        level = EXCLUDED.level,
        sort_order = EXCLUDED.sort_order,
        upgrade_to = EXCLUDED.upgrade_to,
        limits = EXCLUDED.limits,
        catalog_version = EXCLUDED.catalog_version,
        updated_at = now()
    """
)
_UPSERT_FEATURE = text(
    """
    INSERT INTO entitlement_features (key, service, kind, unit, premium_only, description)
    VALUES (:key, :service, :kind, :unit, :premium_only, :description)
    ON CONFLICT (key) DO UPDATE SET
        service = EXCLUDED.service, kind = EXCLUDED.kind, unit = EXCLUDED.unit,
        premium_only = EXCLUDED.premium_only, description = EXCLUDED.description
    """
)
_DROP_REMOVED_FEATURES = text(
    """
    DELETE FROM entitlement_features AS feature
    WHERE feature.key <> ALL (CAST(:keys AS text[]))
      AND NOT EXISTS (SELECT 1 FROM entitlement_overrides WHERE feature_key = feature.key)
    """
)


def _plan_parameters(tier: Tier, version: int) -> dict[str, object]:
    return {
        "code": tier.code,
        "credits_per_period": tier.credits_per_period,
        "sellable": tier.sellable,
        "level": tier.level,
        "sort_order": tier.sort_order,
        "upgrade_to": tier.upgrade_to,
        "limits": json.dumps(dict(tier.limits)),
        "catalog_version": version,
    }


def _feature_parameters(features: FeatureCatalog) -> list[dict[str, object]]:
    return [
        {
            "key": feature.key,
            "service": feature.service,
            "kind": feature.kind,
            "unit": feature.unit,
            "premium_only": feature.premium_only,
            "description": feature.description,
        }
        for feature in features.features
    ]


async def synchronize_catalog(
    engine: AsyncEngine,
    catalog: tuple[FeatureCatalog, Mapping[str, Tier]] | None = None,
) -> None:
    """Zapisuje cechy i plany z katalogu w jednej transakcji; plany nie są usuwane."""
    features, tiers = catalog or load_catalog()
    async with engine.begin() as connection:
        await connection.execute(_UPSERT_FEATURE, _feature_parameters(features))
        await connection.execute(_DROP_REMOVED_FEATURES, {"keys": sorted(features.feature_keys())})
        ordered = sorted(tiers.values(), key=lambda tier: tier.sort_order)
        await connection.execute(
            _UPSERT_PLAN, [_plan_parameters(t, features.version) for t in ordered]
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
