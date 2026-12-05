# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/database.py
# Responsibility:   Implements database.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `python -m server.database`: klastry PostgreSQL Nexusa, role i bazy składników.

  render   [--cluster C] --to DIR [--check]        pg_hba.conf i pg_ident.conf z rejestru
  create   ID --environment E [--no-sudo]          role i bazy składnika w klastrze środowiska
  check    [--cluster C] [--no-sudo]               kontrola „rola bazy”: OK albo lista problemów

Połączenie z klastrem odbywa się przez `sudo -n -u <konto klastra>` (peer); `--no-sudo` przy
uruchomieniu na koncie klastra. Kody wyjścia: 0 — wykonano albo OK, 1 — problemy kontroli albo
błąd, 2 — błąd użycia.
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

from .database_access import render_pg_hba, render_pg_ident
from .database_check import check_cluster
from .database_clusters import (
    CLUSTERS,
    Cluster,
    cluster_account,
    cluster_databases,
    environment_cluster,
)
from .database_psql import Connection
from .database_sql import create_component_database
from .errors import BladInstalacji
from .files import czytaj, roznica, zapisz_atomowo
from .registry import PLIK_REJESTRU, wczytaj_rejestr

FILES = (("pg_hba.conf", render_pg_hba), ("pg_ident.conf", render_pg_ident))


def connection(registry: list[dict], cluster: Cluster, no_sudo: bool) -> Connection:
    account = cluster_account(registry, cluster)
    prefix = () if no_sudo or getpass.getuser() == account else ("sudo", "-n", "-u", account)
    return Connection(cluster.socket_dir, cluster.port, account, prefix)


def _clusters(name: str | None) -> list[Cluster]:
    return [CLUSTERS[name]] if name else list(CLUSTERS.values())


def _render(arguments: argparse.Namespace) -> int:
    registry = wczytaj_rejestr(arguments.registry)
    differences = 0
    for cluster in _clusters(arguments.cluster):
        for name, renderer in FILES:
            target = arguments.to / cluster.name / name
            text = renderer(registry, cluster)
            if not arguments.check:
                zapisz_atomowo(target, text, 0o640)
                print(f"ZAPISANO {target}")
            elif not target.is_file() or czytaj(target) != text:
                differences += 1
                current = czytaj(target) if target.is_file() else ""
                sys.stdout.writelines(roznica(current, text, str(target), f"render {name}"))
    return 1 if differences else 0


def _create(arguments: argparse.Namespace) -> int:
    registry = wczytaj_rejestr(arguments.registry)
    cluster = environment_cluster(arguments.environment)
    databases = [
        b
        for b in cluster_databases(registry, cluster)
        if b.component == arguments.id and b.environment == arguments.environment
    ]
    if not databases:
        raise BladInstalacji(
            f"składnik {arguments.id} nie ma bazy w środowisku {arguments.environment}"
        )
    for database in databases:
        create_component_database(connection(registry, cluster, arguments.no_sudo), database)
        print(
            f"baza {database.database}: role {database.app_role}"
            + (f", {database.migrator_role}" if database.migrator_role else "")
        )
    return 0


def _check(arguments: argparse.Namespace) -> int:
    registry = wczytaj_rejestr(arguments.registry)
    total_problems = 0
    for cluster in _clusters(arguments.cluster):
        problems = check_cluster(
            connection(registry, cluster, arguments.no_sudo), registry, cluster
        )
        print(
            f"rola bazy [{cluster.name}]: "
            + ("OK" if not problems else f"{len(problems)} problemów")
        )
        for problem in problems:
            print(f"  BŁĄD {problem}")
        total_problems += len(problems)
    return 1 if total_problems else 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m server.database", description=__doc__.splitlines()[0]
    )
    parser.add_argument("--registry", type=Path, default=PLIK_REJESTRU)
    subcommands = parser.add_subparsers(dest="command", required=True)

    render = subcommands.add_parser("render", help="pg_hba.conf i pg_ident.conf")
    render.add_argument("--cluster", choices=CLUSTERS)
    render.add_argument("--to", type=Path, required=True)
    render.add_argument("--check", action="store_true")
    render.set_defaults(function=_render)

    create = subcommands.add_parser("create", help="role i bazy składnika")
    create.add_argument("id")
    create.add_argument("--environment", required=True)
    create.add_argument("--no-sudo", action="store_true")
    create.set_defaults(function=_create)

    check = subcommands.add_parser("check", help="kontrola „rola bazy”")
    check.add_argument("--cluster", choices=CLUSTERS)
    check.add_argument("--no-sudo", action="store_true")
    check.set_defaults(function=_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        return int(arguments.function(arguments))
    except BladInstalacji as error:
        print(f"Błąd: {error}", file=sys.stderr)
        return error.kod
    except OSError as error:
        print(f"Błąd: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
