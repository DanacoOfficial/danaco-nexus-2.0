# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Polecenie `python -m services.cli`: `switch`, `migrate` i `run-migration`.

  switch COMPONENT --environment ENV --version WERSJA [--lock PLIK] [--caddy]
  switch --ecosystem --environment ENV --lock PLIK [--caddy]
  migrate COMPONENT --environment ENV --version WERSJA --phase expand|data|contract [--lock PLIK]
  run-migration [--release-dir KATALOG]

Kody wyjścia: 0 powodzenie, 1 odmowa albo błąd operacji, 2 niepoprawne argumenty.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from .errors import SwitchError, SwitchUsageError
from .install import Deployment, deploy_caddy, switch, switch_ecosystem
from .migrate import PHASES, migrate
from .migration_runner import run_migration


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus-platform services", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    switch_parser = commands.add_parser("switch", help="przestawia dowiązanie app środowiska")
    switch_parser.add_argument("component", nargs="?", help="identyfikator składnika")
    switch_parser.add_argument("--environment", required=True)
    switch_parser.add_argument("--version")
    switch_parser.add_argument("--lock", type=Path)
    switch_parser.add_argument("--ecosystem", action="store_true", help="wszystkie składniki zamka")
    switch_parser.add_argument("--caddy", action="store_true", help="po przestawieniu caddy deploy")

    migrate_parser = commands.add_parser("migrate", help="uruchamia jednostkę migracji")
    migrate_parser.add_argument("component")
    migrate_parser.add_argument("--environment", required=True)
    migrate_parser.add_argument("--version", required=True)
    migrate_parser.add_argument("--phase", required=True, choices=PHASES)
    migrate_parser.add_argument("--lock", type=Path)

    runner = commands.add_parser("run-migration", help="polecenie migracji z nexus-release.toml")
    runner.add_argument("--release-dir", type=Path, default=Path.cwd())
    return parser


def _switch(arguments: argparse.Namespace, deployment: Deployment) -> int:
    if arguments.ecosystem:
        if arguments.component or arguments.version:
            raise SwitchUsageError("--ecosystem nie przyjmuje składnika ani --version")
        results = switch_ecosystem(arguments.environment, arguments.lock, deployment)
    else:
        if not arguments.component or not arguments.version:
            raise SwitchUsageError("podaj składnik i --version albo użyj --ecosystem")
        results = [
            switch(
                arguments.component,
                arguments.environment,
                arguments.version,
                deployment,
                arguments.lock,
            )
        ]
    for result in results:
        before = result.previous or "brak"
        print(f"{result.component} {result.environment}: {before} -> {result.version}")
    if arguments.caddy:
        deploy_caddy(arguments.environment, deployment)
    return 0


def main(argv: Sequence[str] | None = None, deployment: Deployment | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        if arguments.command == "run-migration":
            return run_migration(arguments.release_dir)
        deployment = deployment or Deployment()
        if arguments.command == "migrate":
            unit = migrate(
                arguments.component,
                arguments.environment,
                arguments.version,
                arguments.phase,
                deployment,
                arguments.lock,
            )
            print(f"{unit}: migracje fazy {arguments.phase} wykonane")
            return 0
        return _switch(arguments, deployment)
    except SwitchError as error:
        print(f"services: {error}", file=sys.stderr)
        return error.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
