# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres/test_catalog_sync.py
# Responsibility:   Implements test_catalog_sync.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tabele `plans` i `entitlement_features` odtwarzane z katalogu (`features.yaml`, `tiers.yaml`)."""

import json

import pytest
from nexus_billing.entitlements.catalog import load_catalog
from nexus_billing.entitlements.catalog.sync import synchronize_catalog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

pytestmark = pytest.mark.postgres


async def plan_limits(engine: AsyncEngine) -> dict[str, dict[str, int | bool]]:
    async with engine.connect() as connection:
        rows = await connection.execute(text("SELECT code, limits FROM plans"))
    return {row.code: row.limits for row in rows}


async def test_plan_limits_equal_values_from_tiers_file(engine: AsyncEngine) -> None:
    await synchronize_catalog(engine)
    _, tiers = load_catalog()
    stored = await plan_limits(engine)
    assert set(stored) == set(tiers)
    for code, tier in tiers.items():
        assert stored[code] == dict(tier.limits), code


async def test_plan_levels_and_order_come_from_catalog(engine: AsyncEngine) -> None:
    await synchronize_catalog(engine)
    _, tiers = load_catalog()
    async with engine.connect() as connection:
        rows = await connection.execute(
            text("SELECT code, level, sort_order, upgrade_to, credits_per_period FROM plans")
        )
    for row in rows:
        tier = tiers[row.code]
        assert (row.level, row.sort_order, row.upgrade_to, row.credits_per_period) == (
            tier.level, tier.sort_order, tier.upgrade_to, tier.credits_per_period,
        )  # fmt: skip


async def test_features_are_stored_and_repeat_changes_nothing(engine: AsyncEngine) -> None:
    features, _ = load_catalog()
    await synchronize_catalog(engine)
    await synchronize_catalog(engine)
    async with engine.connect() as connection:
        keys = {
            row.key
            for row in await connection.execute(text("SELECT key FROM entitlement_features"))
        }
    assert keys == features.feature_keys()


async def test_edited_limits_are_overwritten_on_next_start(engine: AsyncEngine) -> None:
    await synchronize_catalog(engine)
    async with engine.begin() as connection:
        await connection.execute(
            text("UPDATE plans SET limits = CAST(:value AS jsonb) WHERE code = 'free'"),
            {"value": json.dumps({"home.devices": 999})},
        )
    await synchronize_catalog(engine)
    _, tiers = load_catalog()
    assert (await plan_limits(engine))["free"] == dict(tiers["free"].limits)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
