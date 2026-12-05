# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/repository/cli.py
# Responsibility:   Implements cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `nexus-releases repository create|check`."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from ..errors import ReleaseError, UsageError
from ..gate.config import DEFAULT_TOOL_VERSIONS, load_tool_versions
from .check import check_repository, tracked_files
from .create import create_repository
from .registry import DEFAULT_REGISTRY, RepositoryEntry, load_registry
from .scaffold import repair_repository
from .size import check_file_sizes, check_pull_request_size
from .template import DEFAULT_TEMPLATE


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus-releases repository", description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--tool-versions", type=Path, default=DEFAULT_TOOL_VERSIONS)
    actions = parser.add_subparsers(dest="action", required=True)
    create = actions.add_parser(
        "create", help="zakłada repozytorium ze szkieletu albo dopisuje brakujące pliki szkieletu"
    )
    create.add_argument("id", help="id składnika z rejestru albo `trial`")
    create.add_argument("--directory", type=Path, help="domyślnie ./<nazwa repozytorium>")
    check = actions.add_parser(
        "check", help="porównuje repozytorium ze szkieletem (kod 1 przy uwagach)"
    )
    check.add_argument("--directory", type=Path, default=Path.cwd())
    check.add_argument(
        "--fix", action="store_true", help="dogrywa pliki szkieletu przed kontrolą (bez commita)"
    )
    size = actions.add_parser(
        "size", help="rozmiar plików kodu i, z --base, rozmiar zmiany (kod 1 przy uwagach)"
    )
    size.add_argument("--directory", type=Path, default=Path.cwd())
    size.add_argument("--base", help="gałąź bazowa PR, np. origin/main")
    return parser


def _entry(identifier: str, registry: dict[str, RepositoryEntry]) -> RepositoryEntry:
    if identifier not in registry:
        raise UsageError(f"Id `{identifier}` nie ma wpisu w rejestrze repozytoriów.")
    return registry[identifier]


def _create(arguments: argparse.Namespace) -> int:
    registry = load_registry(arguments.registry, with_trial=True)
    entry = _entry(arguments.id, registry)
    directory = arguments.directory or Path.cwd() / entry.repository
    added = create_repository(
        entry,
        directory,
        tool_versions=load_tool_versions(arguments.tool_versions),
        template=DEFAULT_TEMPLATE,
    )
    for name in added:
        print(f"dopisano: {name}")
    print(f"Szkielet repozytorium {entry.repository} w {directory} jest kompletny.")
    return 0


def _check(arguments: argparse.Namespace) -> int:
    registry = load_registry(arguments.registry, with_trial=True)
    tool_versions = load_tool_versions(arguments.tool_versions)
    if arguments.fix:
        repaired = repair_repository(arguments.directory, registry, tool_versions, DEFAULT_TEMPLATE)
        for name in repaired:
            print(f"naprawiono: {name}")
    findings = check_repository(arguments.directory, registry, tool_versions, DEFAULT_TEMPLATE)
    for finding in findings:
        print(finding)
    if not findings:
        print("Repozytorium zgodne ze szkieletem.")
    return 1 if findings else 0


def _size(arguments: argparse.Namespace) -> int:
    findings = check_file_sizes(arguments.directory, tracked_files(arguments.directory))
    if arguments.base:
        findings += check_pull_request_size(arguments.directory, arguments.base)
    for finding in findings:
        print(finding)
    if not findings:
        print("Rozmiar kodu w limitach.")
    return 1 if findings else 0


def main(argv: Sequence[str]) -> int:
    arguments = _parser().parse_args(list(argv))
    try:
        return {"create": _create, "check": _check, "size": _size}[arguments.action](arguments)
    except ReleaseError as error:
        print(str(error), file=sys.stderr)
        return error.exit_code

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
