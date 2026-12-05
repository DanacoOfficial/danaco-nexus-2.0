# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/entitlements/test_catalog.py
# Responsibility:   Implements test_catalog.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import subprocess
import sys
from dataclasses import replace
from importlib import resources
from pathlib import Path

import pytest

from nexus_billing.entitlements.catalog import (
    CatalogError,
    Tier,
    catalog_violations,
    load_catalog,
    load_features,
    load_tiers,
    plan_rows,
)

CATALOG_DIR = Path(str(resources.files("nexus_billing.entitlements.catalog")))
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
PLAN_CODES = {
    "free",
    "standard",
    "premium",
    "professional",
    "business",
    "ultra",
    "internal_unlimited",
}
PREMIUM_SERVICES = {
    "agent",
    "ai",
    "memory",
    "workspace",
    "builder",
    "studio",
    "video",
    "audio",
    "agents",
}
FREE_APPLICATIONS = {
    "mail",
    "one",
    "cloud",
    "photos",
    "calendar",
    "contacts",
    "password",
    "wallet",
    "chat",
    "search",
}


def test_catalog_matches_schemas_and_rules() -> None:
    features, tiers = load_catalog()
    assert features.version == 1
    assert set(tiers) == PLAN_CODES


def test_home_free_applications_and_premium_services_are_present() -> None:
    features = load_features()
    free = {s.id for s in features.services if s.level == "free"}
    premium = {s.id for s in features.services if s.level == "premium"}
    assert free == FREE_APPLICATIONS | {"home"}
    assert premium == PREMIUM_SERVICES


def test_every_premium_level_plan_unlocks_all_premium_services() -> None:
    features, tiers = load_catalog()
    for tier in tiers.values():
        unlocked = {s.id for s in features.services_for_level(tier.level)}
        expected = PREMIUM_SERVICES if tier.level == "premium" else set()
        assert PREMIUM_SERVICES & unlocked == expected, tier.code


def test_tier_limit_keys_are_subset_of_feature_keys() -> None:
    features, tiers = load_catalog()
    used = {key for tier in tiers.values() for key in tier.limits}
    assert used <= features.feature_keys()


def test_premium_only_features_have_no_positive_value_in_free_and_standard() -> None:
    features, tiers = load_catalog()
    premium_only = {f.key for f in features.features if f.premium_only}
    for code in ("free", "standard"):
        for key, value in tiers[code].limits.items():
            if key in premium_only:
                assert value is not True
                assert value == 0, f"{code}: {key}"


def test_paid_plans_except_ultra_have_upgrade_target() -> None:
    _, tiers = load_catalog()
    for tier in tiers.values():
        if tier.sellable and tier.code != "ultra":
            assert tier.upgrade_to in tiers, tier.code
    assert tiers["ultra"].upgrade_to is None


def test_limits_follow_offer_values() -> None:
    _, tiers = load_catalog()
    assert tiers["free"].limits["storage.bytes"] == 0
    assert tiers["free"].limits["mail.bytes"] == 52_428_800
    assert tiers["free"].limits["wallet.files_bytes"] == 10_485_760
    assert tiers["free"].limits["chat.attachment_max_bytes"] == 10_485_760
    assert tiers["standard"].limits["storage.bytes"] == 104_857_600
    assert tiers["business"].limits["mail.custom_domain"] is True
    assert tiers["business"].limits["org.shared_services"] is True
    assert tiers["internal_unlimited"].limits == {}
    assert tiers["internal_unlimited"].sellable is False


def test_plan_rows_follow_sort_order_and_carry_tier_values() -> None:
    _, tiers = load_catalog()
    rows = plan_rows(tiers)
    assert [row.code for row in rows] == [
        "free",
        "standard",
        "premium",
        "professional",
        "business",
        "ultra",
        "internal_unlimited",
    ]
    assert rows[0].level == "free"
    assert rows[2].limits == tiers["premium"].limits
    assert [row.sort_order for row in rows] == sorted(row.sort_order for row in rows)


def test_check_jsonschema_accepts_tiers_and_features() -> None:
    for name in ("tiers", "features"):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "check_jsonschema",
                "--schemafile",
                str(CATALOG_DIR / f"{name}.schema.json"),
                str(CATALOG_DIR / f"{name}.yaml"),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr


def test_premium_only_positive_value_in_free_is_rejected() -> None:
    features, tiers = load_catalog()
    free = tiers["free"]
    broken = {**tiers, "free": replace(free, limits={**free.limits, "agents.custom": 1})}
    assert any("agents.custom" in text for text in catalog_violations(features, broken))
    flagged = {**tiers, "free": replace(free, limits={**free.limits, "ai.voice": True})}
    assert any("ai.voice" in text for text in catalog_violations(features, flagged))


def test_unknown_limit_key_is_rejected() -> None:
    features, tiers = load_catalog()
    free = tiers["free"]
    broken = {**tiers, "free": replace(free, limits={**free.limits, "mail.unknown": 1})}
    assert any("mail.unknown" in text for text in catalog_violations(features, broken))


def test_missing_upgrade_target_is_rejected() -> None:
    features, tiers = load_catalog()
    broken: dict[str, Tier] = {**tiers, "business": replace(tiers["business"], upgrade_to=None)}
    assert any("business" in text for text in catalog_violations(features, broken))


def test_missing_premium_service_is_rejected() -> None:
    features, tiers = load_catalog()
    trimmed = replace(features, services=tuple(s for s in features.services if s.id != "audio"))
    assert any("Premium" in text for text in catalog_violations(trimmed, tiers))


def test_file_violating_schema_is_rejected(tmp_path: Path) -> None:
    broken = tmp_path / "tiers.yaml"
    broken.write_text("version: 2\ntiers:\n  free: {level: gold, sort_order: 0, limits: {}}\n")
    with pytest.raises(CatalogError, match="niezgodny ze schematem"):
        load_tiers(broken)


def test_price_list_has_no_limits_field() -> None:
    path = REPOSITORY_ROOT / "config" / "catalog" / "pricing.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    assert "limits" not in json.dumps(document)
    assert all("limits" not in plan for plan in document["plans"])

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
