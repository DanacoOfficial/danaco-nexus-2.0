# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/cli.py
# Responsibility:   Implements cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `python -m nexus_releases`: przestawianie kanałów, cofnięcie, lista i sprzątanie."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from .channels import rollback, set_channel
from .environment import LOCKS_VARIABLE, RELEASES_VARIABLE, required_path
from .errors import IntegrityError, ReleaseError, UsageError
from .gate.cli import main as gate_main
from .prune import DEFAULT_KEEP_LATEST, prune
from .release_cli import main_accept, main_artifact
from .release_integrity import ECOSYSTEM_SCOPE, VersionCheck, check_registry, check_store
from .repository.cli import main as repository_main
from .storage import Store, component_store, ecosystem_store
from .versions import version_infos


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus_releases", description=__doc__)
    parser.add_argument("--releases", type=Path, help=f"katalog wydań (albo {RELEASES_VARIABLE})")
    parser.add_argument("--locks", type=Path, help=f"katalog blokad (albo {LOCKS_VARIABLE})")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--component", help="identyfikator składnika")
    target.add_argument("--ecosystem", action="store_true", help="kanały ekosystemu")
    target.add_argument("--all", action="store_true", help="wszystkie składniki i ekosystem (check)")
    commands = parser.add_subparsers(dest="command", required=True)

    set_parser = commands.add_parser("set", help="ustawia kanał na wersję")
    set_parser.add_argument("channel")
    set_parser.add_argument("version")

    rollback_parser = commands.add_parser("rollback", help="kieruje kanał na poprzednią wersję")
    rollback_parser.add_argument("channel")
    rollback_parser.add_argument("number", nargs="?", type=int, default=1)

    versions_parser = commands.add_parser("versions", help="wersje z kanałami i danymi manifestu")
    versions_parser.add_argument("--json", action="store_true")

    prune_parser = commands.add_parser("prune", help="usuwa wersje, których nic nie wskazuje")
    prune_parser.add_argument("--keep-latest", dest="latest", type=int, default=DEFAULT_KEEP_LATEST)
    prune_parser.add_argument(
        "--execute", dest="execute", action="store_true", help="bez tego tylko podgląd"
    )

    check_parser = commands.add_parser(
        "check", help="sprawdza sumy każdej wersji wskazanej kanałem (kod 1 przy rozbieżności)"
    )
    check_parser.add_argument("--json", action="store_true")
    return parser


def _directory(argument: Path | None, variable: str, description: str) -> Path:
    return required_path(argument, variable, description)


def _store(arguments: argparse.Namespace) -> Store:
    if arguments.all:
        raise UsageError("--all dotyczy tylko polecenia check.")
    registry = _directory(arguments.releases, RELEASES_VARIABLE, "katalog wydań")
    locks = _directory(arguments.locks, LOCKS_VARIABLE, "katalog blokad")
    if arguments.ecosystem:
        return ecosystem_store(registry, locks)
    return component_store(registry, arguments.component, locks)


def _print_versions(store: Store, as_json: bool) -> None:
    infos = version_infos(store)
    if as_json:
        rows = [asdict(info) | {"rollback_target": info.rollback_targets} for info in infos]
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    for info in infos:
        channels = ", ".join(info.channels) or "-"
        print(
            f"{info.version}  {channels}  commit={info.commit or '-'}  PR={info.pull_request or '-'}"
        )


def _print_checks(results: list[VersionCheck], as_json: bool) -> None:
    if as_json:
        print(
            json.dumps([asdict(result) | {"ok": result.ok} for result in results], ensure_ascii=False)
        )
        return
    for result in results:
        stan = "OK" if result.ok else f"BŁĄD: {result.problem}"
        print(f"{result.scope}  {result.version}  {', '.join(result.channels)}  {stan}")
    mismatched = sum(1 for result in results if not result.ok)
    print(f"sprawdzone wersje: {len(results)}, niezgodne: {mismatched}")


def _run_check(arguments: argparse.Namespace) -> int:
    registry = _directory(arguments.releases, RELEASES_VARIABLE, "katalog wydań")
    locks = _directory(arguments.locks, LOCKS_VARIABLE, "katalog blokad")
    if arguments.all:
        results = check_registry(registry, locks)
    elif arguments.ecosystem:
        results = check_store(ecosystem_store(registry, locks), ECOSYSTEM_SCOPE)
    else:
        store = component_store(registry, arguments.component, locks)
        results = check_store(store, f"apps/{arguments.component}")
    _print_checks(results, arguments.json)
    return 0 if all(result.ok for result in results) else IntegrityError.exit_code


def _rollback_window(arguments: argparse.Namespace) -> tuple[Store, str] | None:
    """Ekosystem, którego zamki chronią wersje sprzątanego składnika; dla ekosystemu brak."""
    if arguments.ecosystem:
        return None
    registry = _directory(arguments.releases, RELEASES_VARIABLE, "katalog wydań")
    locks = _directory(arguments.locks, LOCKS_VARIABLE, "katalog blokad")
    return ecosystem_store(registry, locks), arguments.component


def _execute(arguments: argparse.Namespace) -> int:
    if arguments.command == "check":
        return _run_check(arguments)
    store = _store(arguments)
    if arguments.command == "set":
        previous = set_channel(store, arguments.channel, arguments.version)
        print(f"{arguments.channel}: {previous or 'brak'} -> {arguments.version}")
    elif arguments.command == "rollback":
        withdrawn, target = rollback(store, arguments.channel, arguments.number)
        print(f"{arguments.channel} cofnięty: {withdrawn or 'brak'} -> {target}")
    elif arguments.command == "versions":
        _print_versions(store, arguments.json)
    else:
        removable = prune(
            store,
            execute=arguments.execute,
            rollback_window=_rollback_window(arguments),
            latest=arguments.latest,
        )
        label = "usunięte" if arguments.execute else "do usunięcia (podgląd, bez --execute)"
        print(f"{label}: {len(removable)}")
        for version in removable:
            print(f"  {version}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["gate"]:
        return gate_main(argv[1:])
    if argv[:1] == ["repository"]:
        return repository_main(argv[1:])
    if argv[:1] == ["artifact"]:
        return main_artifact(argv[1:])
    if argv[:1] == ["accept"]:
        return main_accept(argv[1:])
    arguments = _parser().parse_args(argv)
    try:
        return _execute(arguments)
    except ReleaseError as error:
        print(str(error), file=sys.stderr)
        return error.exit_code

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
