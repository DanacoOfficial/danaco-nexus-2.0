# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/cli.py
# Responsibility:   Implements cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`nexus-billing-cli`: polecenia operatora i budowy. Dziś: `catalog check|build|stripe-prices`."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from nexus_billing.catalog.build import build_pricing_file, write_stripe_prices
from nexus_billing.catalog.loading import load_pricing
from nexus_billing.catalog.pricing import PricingError
from nexus_billing.config import ENVIRONMENTS

EXIT_OK = 0
EXIT_ERROR = 1
DEFAULT_DIRECTORY = Path("services/billing-api/config/catalog")
DEFAULT_OUTPUT = Path("dist/catalog")


def _catalog_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    catalog = commands.add_parser("catalog", help="cennik: kontrola i budowa plików")
    catalog.add_argument("--directory", type=Path, default=DEFAULT_DIRECTORY)
    actions = catalog.add_subparsers(dest="action", required=True)
    actions.add_parser("check", help="sprawdza cennik schematem i regułami")
    build = actions.add_parser("build", help="buduje cennik dla witryny (dist/catalog/pricing.json)")
    build.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    prices = actions.add_parser("stripe-prices", help="zapisuje ceny wymagane w Stripe")
    prices.add_argument("--environment", choices=ENVIRONMENTS, required=True)
    prices.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)


def run_catalog(arguments: argparse.Namespace) -> int:
    document, catalog = load_pricing(arguments.directory)
    if arguments.action == "build":
        print(build_pricing_file(arguments.directory, document, arguments.output))
    elif arguments.action == "stripe-prices":
        print(write_stripe_prices(catalog, arguments.environment, arguments.output))
    else:
        print(f"Cennik poprawny: wersja {catalog.version}, planów {len(catalog.plans)}.")
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nexus-billing-cli", description=__doc__)
    _catalog_parser(parser.add_subparsers(dest="command", required=True))
    arguments = parser.parse_args(argv)
    try:
        return run_catalog(arguments)
    except PricingError as error:
        print(f"Błąd cennika: {error}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
