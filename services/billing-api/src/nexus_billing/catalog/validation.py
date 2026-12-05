# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/catalog/validation.py
# Responsibility:   Implements validation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Walidator `pricing.json`: schemat JSON 2020-12 i reguły zgodności z `tiers.yaml` i `features.yaml`."""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from nexus_billing.catalog.pricing import PERIOD_KEYS, SCHEMA_FILE, PricingError, to_minor
from nexus_billing.entitlements.catalog import FeatureCatalog, Tier

SOLD_PLAN_CODES = frozenset({"free", "standard", "premium", "professional", "business", "ultra"})
PREMIUM_SERVICE_PLANS = frozenset({"premium", "professional", "business", "ultra"})
FORBIDDEN_FIELDS = ("limits", "technicalLimits")
FORBIDDEN_WORDS = re.compile(
    r"kredyt|[żz]eton|\btoken|anthropic|claude|openai|\bgpt|gemini|llama|mistral", re.IGNORECASE
)
PLACEHOLDER = re.compile(r"<[^>]*>")


def read_schema(directory: Path) -> dict[str, Any]:
    try:
        schema: dict[str, Any] = json.loads((directory / SCHEMA_FILE).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise PricingError(f"nie udało się wczytać {SCHEMA_FILE}: {error}") from error
    return schema


def validate_document(
    document: Mapping[str, Any],
    schema: Mapping[str, Any],
    tiers: Mapping[str, Tier],
    features: FeatureCatalog,
    *,
    source: bool = True,
) -> list[str]:
    """Zwraca listę naruszeń; pusta lista oznacza cennik poprawny.

    `source=True` dotyczy pliku źródłowego (bez pola `limity`), `False` — pliku zbudowanego.
    """
    errors = _schema_errors(document, schema)
    if errors:
        return errors
    plans = document["plans"]
    errors += _code_errors(document, tiers)
    errors += _application_errors(plans, features)
    errors += _price_errors(plans, document["yearMonths"])
    errors += _text_errors(document)
    if source:
        errors += [
            f"pole {name} jest zabronione w pliku źródłowym" for name in _forbidden(document)
        ]
    return errors


def _schema_errors(document: Mapping[str, Any], schema: Mapping[str, Any]) -> list[str]:
    found = sorted(
        Draft202012Validator(schema).iter_errors(document), key=lambda error: list(error.path)
    )
    return [
        f"schemat: {'/'.join(str(part) for part in error.path) or '/'}: {error.message}"
        for error in found
    ]


def _code_errors(document: Mapping[str, Any], tiers: Mapping[str, Tier]) -> list[str]:
    sold = [plan["code"] for plan in document["plans"]]
    internal = [plan["code"] for plan in document["internal"]]
    counts = Counter(sold + internal)
    errors = [f"kod {code} powtórzony" for code, count in sorted(counts.items()) if count > 1]
    errors += [
        f"kod {code} nie istnieje w tiers.yaml" for code in sold + internal if code not in tiers
    ]
    if set(sold) != SOLD_PLAN_CODES:
        errors.append(f"plany sprzedawane muszą mieć kody {', '.join(sorted(SOLD_PLAN_CODES))}")
    errors += [
        f"plan wewnętrzny {code} musi mieć sellable=false w tiers.yaml"
        for code in internal
        if code in tiers and tiers[code].sellable
    ]
    return errors


def _application_errors(plans: list[dict[str, Any]], features: FeatureCatalog) -> list[str]:
    free_apps = {service.id for service in features.services if service.level == "free"}
    premium_services = {service.id for service in features.services if service.level == "premium"}
    errors = []
    for plan in plans:
        code = plan["code"]
        if code == "free" and set(plan.get("apps", ())) != free_apps:
            errors.append("plan free: aplikacje muszą być dokładnie Nexus Home i 10 aplikacji Free")
        if code != "free" and plan.get("apps"):
            errors.append(f"plan {code}: lista aplikacji dotyczy wyłącznie planu free")
        expected = premium_services if code in PREMIUM_SERVICE_PLANS else set()
        if set(plan.get("services", ())) != expected:
            errors.append(f"plan {code}: usługi Premium niezgodne z poziomem planu")
    return errors


def _price_errors(plans: list[dict[str, Any]], year_months: int) -> list[str]:
    errors = []
    for plan in plans:
        code, price = plan["code"], plan["price"]
        if code == "free":
            if price["month"] != 0 or price["year"] != 0 or "stripeLookupKeys" in plan:
                errors.append("plan free: cena 0 i brak kluczy Stripe")
            continue
        if "stripeLookupKeys" not in plan:
            errors.append(f"plan {code}: brak stripeLookupKeys")
        if to_minor(price["year"]) != year_months * to_minor(price["month"]):
            errors.append(f"plan {code}: cena roczna musi być {year_months} × miesięczna")
        if price["month"] <= 0:
            errors.append(f"plan {code}: cena miesięczna musi być dodatnia")
        errors += _lookup_key_errors(code, plan.get("stripeLookupKeys", {}))
    return errors


def _lookup_key_errors(code: str, keys: Mapping[str, str]) -> list[str]:
    errors = []
    for period, key in PERIOD_KEYS.items():
        if key in keys and keys[key] != f"nexus_{code}_{period}":
            errors.append(f"plan {code}: klucz ceny {key} musi mieć postać nexus_{code}_{period}")
    return errors


def _texts(document: Mapping[str, Any]) -> Iterator[tuple[str, str]]:
    yield "decision", document["decision"]
    for plan in document["plans"]:
        yield f"plan {plan['code']} nazwa", plan["name"]
        for index, line in enumerate(plan["contents"]):
            yield f"plan {plan['code']} zawartosc[{index}]", line


def _text_errors(document: Mapping[str, Any]) -> list[str]:
    errors = []
    for place, text in _texts(document):
        if FORBIDDEN_WORDS.search(text):
            errors.append(f"{place}: treść zawiera termin wewnętrzny (kredyty, silnik, dostawca)")
        if PLACEHOLDER.search(text):
            errors.append(f"{place}: treść zawiera niewypełniony szablon")
        if place.endswith("]") and re.search(r"\d", text):
            errors.append(f"{place}: liczby limitów wpisywane są wyłącznie w tiers.yaml")
    return errors


def _forbidden(node: Any) -> Iterator[str]:
    if isinstance(node, Mapping):
        for key, value in node.items():
            if key in FORBIDDEN_FIELDS:
                yield key
            yield from _forbidden(value)
    elif isinstance(node, list):
        for item in node:
            yield from _forbidden(item)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
