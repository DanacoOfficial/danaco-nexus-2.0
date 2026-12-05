# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/entitlements/catalog/rules.py
# Responsibility:   Implements rules.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Reguła zgodności katalogu (billing.md, rozdział „Reguła zgodności katalogu”)."""

from collections.abc import Mapping

from nexus_billing.entitlements.catalog.loader import FeatureCatalog, Tier

PREMIUM_SERVICE_COUNT = 9
FREE_APPLICATION_COUNT = 10
HOME_SERVICE_ID = "home"


def _is_positive(value: int | bool) -> bool:
    return value is True or (not isinstance(value, bool) and value != 0)


def catalog_violations(features: FeatureCatalog, tiers: Mapping[str, Tier]) -> list[str]:
    violations: list[str] = []
    violations += _service_violations(features)
    violations += _key_violations(features, tiers)
    violations += _premium_only_violations(features, tiers)
    violations += _upgrade_violations(tiers)
    return violations


def _service_violations(features: FeatureCatalog) -> list[str]:
    service_ids = {service.id for service in features.services}
    free = [s for s in features.services if s.level == "free" and s.id != HOME_SERVICE_ID]
    premium = [s for s in features.services if s.level == "premium"]
    violations = []
    if HOME_SERVICE_ID not in service_ids:
        violations.append("brak usługi home (Nexus Home)")
    if len(free) != FREE_APPLICATION_COUNT:
        violations.append(f"aplikacji Free jest {len(free)}, wymagane {FREE_APPLICATION_COUNT}")
    if len(premium) != PREMIUM_SERVICE_COUNT:
        violations.append(f"usług Premium jest {len(premium)}, wymagane {PREMIUM_SERVICE_COUNT}")
    unknown = {f.service for f in features.features} - service_ids
    violations += [f"cecha odwołuje się do nieznanej usługi {name}" for name in sorted(unknown)]
    return violations


def _key_violations(features: FeatureCatalog, tiers: Mapping[str, Tier]) -> list[str]:
    known = features.feature_keys()
    return [
        f"plan {tier.code}: klucz {key} spoza features.yaml"
        for tier in tiers.values()
        for key in tier.limits
        if key not in known
    ]


def _premium_only_violations(features: FeatureCatalog, tiers: Mapping[str, Tier]) -> list[str]:
    premium_only = {f.key for f in features.features if f.premium_only}
    premium_service_ids = {s.id for s in features.services if s.level == "premium"}
    violations = [
        f"cecha {f.key} usługi Premium nie ma premium_only=true"
        for f in features.features
        if f.service in premium_service_ids and not f.premium_only
    ]
    violations += [
        f"cecha {f.key} ma premium_only=true w usłudze Free"
        for f in features.features
        if f.service not in premium_service_ids and f.premium_only
    ]
    violations += [
        f"plan {tier.code}: cecha premium_only {key} ma wartość {value!r}"
        for tier in tiers.values()
        if tier.level in {"free", "standard"}
        for key, value in tier.limits.items()
        if key in premium_only and _is_positive(value)
    ]
    return violations


def _upgrade_violations(tiers: Mapping[str, Tier]) -> list[str]:
    violations = []
    for tier in tiers.values():
        if not tier.sellable or tier.code == "ultra":
            continue
        if tier.upgrade_to is None:
            violations.append(f"plan {tier.code} bez upgrade_to")
        elif tier.upgrade_to not in tiers:
            violations.append(
                f"plan {tier.code}: upgrade_to wskazuje nieznany plan {tier.upgrade_to}"
            )
    return violations

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
