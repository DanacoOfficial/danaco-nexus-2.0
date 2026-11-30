# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wczytanie `cennik.json`: ceny netto, kody planów, klucze cen Stripe i kwoty przedłużenia."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

PRICING_FILE = "cennik.json"
SCHEMA_FILE = "cennik.schema.json"
PERIODS = ("month", "year")
PERIOD_KEYS = {"month": "miesiac", "year": "rok"}
MINOR_PER_MAJOR = 100


class PricingError(ValueError):
    """Cennik jest niezgodny ze schematem albo z regułami katalogu."""


@dataclass(frozen=True)
class PlanPricing:
    code: str
    name: str
    group: str
    month_minor: int
    year_minor: int
    lookup_keys: Mapping[str, str]
    applications: tuple[str, ...]
    services: tuple[str, ...]
    featured: bool
    includes: tuple[str, ...]

    @property
    def paid(self) -> bool:
        return bool(self.lookup_keys)

    def price_minor(self, period: str) -> int:
        return self.month_minor if period == "month" else self.year_minor


@dataclass(frozen=True)
class PricingCatalog:
    version: str
    decision: str
    currency: str
    vat_rate: int
    year_months: int
    plans: tuple[PlanPricing, ...]
    internal_codes: tuple[str, ...]
    top_up_amounts_minor: tuple[int, ...]
    top_up_ai_plans_only: bool

    def plan(self, code: str) -> PlanPricing | None:
        return next((plan for plan in self.plans if plan.code == code), None)


def to_minor(amount: float) -> int:
    """Kwota w złotych zapisana w pliku jako liczba na grosze; kwota z ułamkiem grosza to błąd."""
    minor = Decimal(str(amount)) * MINOR_PER_MAJOR
    if minor != minor.to_integral_value():
        raise PricingError(f"kwota {amount} nie jest wielokrotnością grosza")
    return int(minor)


def read_document(directory: Path, name: str = PRICING_FILE) -> dict[str, Any]:
    try:
        return cast("dict[str, Any]", json.loads((directory / name).read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError) as error:
        raise PricingError(f"nie udało się wczytać {name}: {error}") from error


def parse_pricing(document: Mapping[str, Any]) -> PricingCatalog:
    """Buduje model z dokumentu już sprawdzonego przez `validation.validate_document`."""
    return PricingCatalog(
        version=document["wersjaKatalogu"],
        decision=document["decyzja"],
        currency=document["waluta"],
        vat_rate=document["vat"],
        year_months=document["rokZaMiesiecy"],
        plans=tuple(_plan(item) for item in document["plany"]),
        internal_codes=tuple(item["kod"] for item in document["wewnetrzne"]),
        top_up_amounts_minor=tuple(to_minor(value) for value in document["przedluzenie"]["kwoty"]),
        top_up_ai_plans_only=document["przedluzenie"]["tylkoPlanyZAI"],
    )


def _plan(item: Mapping[str, Any]) -> PlanPricing:
    keys = item.get("stripeLookupKeys", {})
    return PlanPricing(
        code=item["kod"],
        name=item["nazwa"],
        group=item["grupa"],
        month_minor=to_minor(item["cena"]["miesiac"]),
        year_minor=to_minor(item["cena"]["rok"]),
        lookup_keys={period: keys[key] for period, key in PERIOD_KEYS.items() if key in keys},
        applications=tuple(item.get("aplikacje", ())),
        services=tuple(item.get("uslugi", ())),
        featured=bool(item.get("wyrozniony", False)),
        includes=tuple(item["zawartosc"]),
    )
