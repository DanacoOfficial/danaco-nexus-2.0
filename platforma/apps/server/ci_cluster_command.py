# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Polecenie `python -m server.ci_cluster_command`: klaster PostgreSQL testowy CI.

  render --to DIR [--check]   pg_hba.conf, pg_ident.conf, role.sql i cleanup.sql
  prepare                     (root) katalogi, initdb i pliki konfiguracji w katalogu klastra
  role                        zakłada rolę nexus_ci z CREATEDB (klaster musi działać)
  cleanup                     usuwa bazy starsze niż 6 godzin
  check                       kontrola roli i konfiguracji: OK albo lista problemów

Kody wyjścia: 0 — wykonano albo OK, 1 — problemy kontroli albo błąd, 2 — błąd użycia.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from services.files import czytaj, zapisz_atomowo

from . import ci_cluster_ops as ops
from .ci_cluster import CLUSTER_HOME, CONFIG_DIR, DATA_DIR, config_files
from .database_psql import run_sql
from .errors import BladInstalacji
from .system_settings import WLASCICIEL_CI


def _render(arguments: argparse.Namespace) -> int:
    differences = 0
    for name, text in config_files().items():
        target = arguments.to / name
        if not arguments.check:
            zapisz_atomowo(target, text, 0o640)
            print(f"ZAPISANO {target}")
        elif not target.is_file() or czytaj(target) != text:
            print(f"RÓŻNICA {target}")
            differences += 1
    return 1 if differences else 0


def _prepare(_: argparse.Namespace) -> int:
    if os.geteuid() != 0:
        raise BladInstalacji("prepare wymaga uprawnień roota")
    CLUSTER_HOME.mkdir(parents=True, exist_ok=True)
    os.chmod(CLUSTER_HOME, 0o755)  # noqa: S103 - katalog domowy przejściowy do data i config
    DATA_DIR.mkdir(exist_ok=True)
    shutil.chown(DATA_DIR, user=WLASCICIEL_CI, group=WLASCICIEL_CI)
    os.chmod(DATA_DIR, 0o700)
    CONFIG_DIR.mkdir(exist_ok=True)
    shutil.chown(CONFIG_DIR, user=0, group=WLASCICIEL_CI)
    os.chmod(CONFIG_DIR, 0o750)  # noqa: S103 - konto klastra czyta przez grupę
    created = ops.initialize_data(DATA_DIR, ("runuser", "-u", WLASCICIEL_CI, "--"))
    written = ops.write_config()
    print(
        f"prepare: klaster {'założony' if created else 'już istnieje'}, zapisano plików: {len(written)}"
    )
    return 0


def _role(_: argparse.Namespace) -> int:
    ops.ensure_role(ops.admin_connection())
    print("role: nexus_ci gotowa")
    return 0


def _cleanup(_: argparse.Namespace) -> int:
    dropped = run_sql(ops.admin_connection(), config_files()["cleanup.sql"])
    print(f"cleanup: usunięto baz: {len(dropped)}")
    return 0


def _check(_: argparse.Namespace) -> int:
    problems = ops.check(ops.admin_connection())
    problems += ops.config_differences()
    for problem in problems:
        print(f"PROBLEM {problem}")
    print("OK" if not problems else f"problemy: {len(problems)}")
    return 1 if problems else 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m server.ci_cluster_command", description=__doc__.splitlines()[0]
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    render = subcommands.add_parser("render", help="pliki konfiguracji klastra")
    render.add_argument("--to", type=Path, required=True)
    render.add_argument("--check", action="store_true")
    render.set_defaults(function=_render)
    for name, function, help_text in (
        ("prepare", _prepare, "katalogi, initdb i konfiguracja (root)"),
        ("role", _role, "rola nexus_ci"),
        ("cleanup", _cleanup, "usunięcie baz starszych niż 6 godzin"),
        ("check", _check, "kontrola roli i konfiguracji"),
    ):
        subcommands.add_parser(name, help=help_text).set_defaults(function=function)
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
