# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/events_check.py
# Responsibility:   Implements events_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Podpolecenie `nexus-contract check-events`."""

import argparse
import sys
from pathlib import Path

from nexus_events.contract_check import (
    ContractCheckError,
    EventContracts,
    check_registry,
    check_repository,
    load_declaration,
)

DEFAULT_DECLARATION = Path("contracts/events.json")


def add_parser(commands: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    parser = commands.add_parser(
        "check-events",
        help="sprawdź publikacje i grupy konsumentów składnika względem rejestru typów zdarzeń",
    )
    parser.add_argument("--declaration", type=Path, default=DEFAULT_DECLARATION)
    parser.add_argument("--source", type=Path, default=Path("."), help="katalog kodu do skanu")
    parser.add_argument("--no-scan", action="store_true", help="tylko deklaracja, bez skanu kodu")
    parser.add_argument(
        "--contracts-dir", type=Path, help="katalog contracts/events (domyślnie z pakietu)"
    )
    parser.add_argument(
        "--registry-only",
        action="store_true",
        help="tylko schematy całego rejestru (kontrola jakości nexus-releases)",
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    try:
        contracts = EventContracts.load(args.contracts_dir)
        if args.registry_only:
            problems = check_registry(contracts)
        else:
            declaration = load_declaration(args.declaration)
            problems = check_repository(
                contracts, declaration, None if args.no_scan else args.source
            )
    except ContractCheckError as error:
        print(error, file=sys.stderr)
        return 1
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print("zdarzenia zgodne z rejestrem typów")
    return 1 if problems else 0

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
