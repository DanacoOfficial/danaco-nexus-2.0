# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/entitlements/catalog/loader.py
# Responsibility:   Implements loader.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wczytanie i walidacja schematem katalogów cech (`features.yaml`) i poziomów (`tiers.yaml`)."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any, cast

import yaml
from jsonschema import Draft202012Validator

LimitValue = int | bool


class CatalogError(ValueError):
    """Plik katalogu jest niezgodny ze schematem albo z regułami zgodności."""


@dataclass(frozen=True)
class Service:
    id: str
    name: str
    repository: str
    level: str


@dataclass(frozen=True)
class Feature:
    key: str
    service: str
    kind: str
    unit: str | None
    premium_only: bool
    description: str


@dataclass(frozen=True)
class FeatureCatalog:
    version: int
    services: tuple[Service, ...]
    features: tuple[Feature, ...]

    def feature_keys(self) -> frozenset[str]:
        return frozenset(feature.key for feature in self.features)

    def services_for_level(self, level: str) -> tuple[Service, ...]:
        """Usługi odblokowane przez poziom planu: Premium obejmuje także usługi Free."""
        allowed = {"free": {"free"}, "standard": {"free"}, "premium": {"free", "premium"}}[level]
        return tuple(service for service in self.services if service.level in allowed)


@dataclass(frozen=True)
class Tier:
    code: str
    level: str
    sort_order: int
    upgrade_to: str | None
    sellable: bool
    credits_per_period: int | None
    limits: Mapping[str, LimitValue]


@dataclass(frozen=True)
class PlanRow:
    """Klasa opisuje kolumny tabeli `plans`, które wypełnia się wyłącznie z `tiers.yaml`."""

    code: str
    level: str
    sort_order: int
    limits: Mapping[str, LimitValue]


def _package_file(name: str) -> Path:
    return Path(str(resources.files("nexus_billing.entitlements.catalog") / name))


def _read_validated(yaml_path: Path, schema_path: Path) -> dict[str, Any]:
    document = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = sorted(
        Draft202012Validator(schema).iter_errors(document), key=lambda error: list(error.path)
    )
    if errors:
        details = "; ".join(
            f"{'/'.join(str(part) for part in error.path) or '/'}: {error.message}"
            for error in errors
        )
        raise CatalogError(f"{yaml_path.name} niezgodny ze schematem: {details}")
    return cast("dict[str, Any]", document)


def load_features(path: Path | None = None) -> FeatureCatalog:
    document = _read_validated(
        path or _package_file("features.yaml"), _package_file("features.schema.json")
    )
    return FeatureCatalog(
        version=document["version"],
        services=tuple(Service(**item) for item in document["services"]),
        features=tuple(Feature(**item) for item in document["features"]),
    )


def load_tiers(path: Path | None = None) -> dict[str, Tier]:
    document = _read_validated(
        path or _package_file("tiers.yaml"), _package_file("tiers.schema.json")
    )
    return {
        code: Tier(
            code=code,
            level=body["level"],
            sort_order=body["sort_order"],
            upgrade_to=body.get("upgrade_to"),
            sellable=body.get("sellable", True),
            credits_per_period=body.get("credits_per_period"),
            limits=dict(body["limits"]),
        )
        for code, body in document["tiers"].items()
    }


def plan_rows(tiers: Mapping[str, Tier]) -> list[PlanRow]:
    return [
        PlanRow(code=tier.code, level=tier.level, sort_order=tier.sort_order, limits=tier.limits)
        for tier in sorted(tiers.values(), key=lambda item: item.sort_order)
    ]


def load_catalog() -> tuple[FeatureCatalog, dict[str, Tier]]:
    """Wczytuje oba pliki i odrzuca zestaw niezgodny z regułą zgodności katalogu."""
    from nexus_billing.entitlements.catalog.rules import catalog_violations

    features = load_features()
    tiers = load_tiers()
    violations = catalog_violations(features, tiers)
    if violations:
        raise CatalogError("; ".join(violations))
    return features, tiers

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
