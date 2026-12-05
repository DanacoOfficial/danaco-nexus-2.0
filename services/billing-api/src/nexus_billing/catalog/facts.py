# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/catalog/facts.py
# Responsibility:   Implements facts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wiążące fakty o planach wyprowadzone z `pricing.json` i `tiers.yaml` oraz plik
`docs/architecture/billing/pricing-facts.md`.

    python -m nexus_billing.catalog.facts            # lista faktów (Markdown)
    python -m nexus_billing.catalog.facts --json     # to samo jako JSON
    python -m nexus_billing.catalog.facts --check  # cennik poprawny i
    docs/architecture/billing/pricing-facts.md aktualny
    python -m nexus_billing.catalog.facts --write   # zapisuje
    docs/architecture/billing/pricing-facts.md

Fakty nie są wpisywane drugi raz: ceny pochodzą z `pricing.json`, liczby limitów z `tiers.yaml`.
Powierzchnie renderują liczby z pliku `dist/catalog/pricing.json`, więc teksty innych repozytoriów
nie są tu skanowane.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from nexus_billing.catalog.loading import load_pricing
from nexus_billing.catalog.pricing import PricingCatalog, PricingError
from nexus_billing.entitlements.catalog import Tier, load_tiers

DEFAULT_DIRECTORY = Path("services/billing-api/config/catalog")
DEFAULT_FILE = Path("docs/architecture/billing/pricing-facts.md")
BASE_PLAN = "premium"
MINOR_PER_MAJOR = Decimal(100)
HEADER = (
    "# Fakty o planach\n\n"
    "Plik generowany poleceniem `python -m nexus_billing.catalog.facts --write` z `pricing.json` "
    "i `tiers.yaml`. Nie edytuj go ręcznie.\n"
)


@dataclass(frozen=True)
class PlanFacts:
    code: str
    name: str
    level: str
    price_month_net_minor: int
    price_year_net_minor: int
    price_month_gross_minor: int
    price_year_gross_minor: int
    work_scope_multiplier: int
    limits: Mapping[str, int | bool]


def gross_minor(net_minor: int, vat_rate: int) -> int:
    """Funkcja zwraca kwotę brutto w groszach, zaokrągloną do pełnego grosza (połowa w górę)."""
    gross = Decimal(net_minor) * (100 + vat_rate) / 100
    return int(gross.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def build_facts(catalog: PricingCatalog, tiers: Mapping[str, Tier]) -> list[PlanFacts]:
    base = tiers[BASE_PLAN].credits_per_period or 1
    facts = []
    for plan in catalog.plans:
        tier = tiers[plan.code]
        multiplier = round((tier.credits_per_period or 0) / base)
        facts.append(
            PlanFacts(
                code=plan.code,
                name=plan.name,
                level=tier.level,
                price_month_net_minor=plan.month_minor,
                price_year_net_minor=plan.year_minor,
                price_month_gross_minor=gross_minor(plan.month_minor, catalog.vat_rate),
                price_year_gross_minor=gross_minor(plan.year_minor, catalog.vat_rate),
                work_scope_multiplier=multiplier,
                limits=dict(sorted(tier.limits.items())),
            )
        )
    return facts


def _zloty(minor: int) -> str:
    whole, cents = divmod(minor, 100)
    return f"{whole:,}".replace(",", " ") + f",{cents:02d} zł"


def render_markdown(catalog: PricingCatalog, facts: Sequence[PlanFacts]) -> str:
    lines = [
        HEADER,
        (
            f"Wersja katalogu: {catalog.version}. Ceny netto; VAT {catalog.vat_rate}%; "
            f"płatność roczna to {catalog.year_months} × cena miesięczna.\n"
        ),
        "## Ceny\n",
        "| Plan | Kod | Netto / miesiąc | Brutto / miesiąc | Netto / rok | Brutto / rok |",
        "|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {fact.name} | `{fact.code}` | {_zloty(fact.price_month_net_minor)} "
        f"| {_zloty(fact.price_month_gross_minor)} | {_zloty(fact.price_year_net_minor)} "
        f"| {_zloty(fact.price_year_gross_minor)} |"
        for fact in facts
    ]
    lines += [
        "",
        "## Zakres pracy Agenta względem Personal Premium\n",
        "| Plan | Krotność |",
        "|---|---|",
    ]
    lines += [
        f"| {fact.name} | ×{fact.work_scope_multiplier} |"
        for fact in facts
        if fact.work_scope_multiplier
    ]
    lines += ["", "## Limity\n"]
    for fact in facts:
        lines += [f"### {fact.name}\n", "| Klucz | Wartość |", "|---|---|"]
        lines += [f"| `{key}` | {value} |" for key, value in fact.limits.items()]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nexus_billing.catalog.facts", description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_DIRECTORY)
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE)
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--check", action="store_true", dest="check")
    parser.add_argument("--write", action="store_true", dest="write")
    arguments = parser.parse_args(argv)
    try:
        _, catalog = load_pricing(arguments.directory)
    except PricingError as error:
        print(f"Błąd cennika: {error}", file=sys.stderr)
        return 1
    facts = build_facts(catalog, load_tiers())
    markdown = render_markdown(catalog, facts)
    if arguments.check:
        return _check(arguments.file, markdown)
    if arguments.write:
        arguments.file.write_text(markdown, encoding="utf-8")
    elif arguments.as_json:
        print(json.dumps([asdict(fact) for fact in facts], ensure_ascii=False, indent=2))
    else:
        print(markdown, end="")
    return 0


def _check(path: Path, expected: str) -> int:
    current = path.read_text(encoding="utf-8") if path.is_file() else None
    if current != expected:
        print(f"{path} nie odpowiada cennikowi; uruchom --write.", file=sys.stderr)
        return 1
    print(f"{path} aktualny.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
