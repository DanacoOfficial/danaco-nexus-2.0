# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/release_cli.py
# Responsibility:   Implements release_cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenia `nexus-releases artifact build` i `nexus-releases accept`."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from .artifact import BuildRequest, build_artifact
from .environment import (
    LOCKS_VARIABLE,
    PUBLIC_KEY_VARIABLE,
    PUBLISHED_VARIABLE,
    RELEASES_VARIABLE,
    SIGNING_KEY_VARIABLE,
    SIGNING_PASSWORD_VARIABLE,
    SOURCES_VARIABLE,
    optional_path,
    required_path,
)
from .errors import ReleaseError
from .events import ReleaseLog
from .intake import IntakeSettings, accept_all, accept_one, default_checks, describe


def _artifact_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus-releases artifact build", description=__doc__)
    parser.add_argument(
        "--directory",
        type=Path,
        default=Path.cwd(),
        help="kod aplikacji (repozytorium wewnętrzne)",
    )
    parser.add_argument(
        "--report",
        type=Path,
        help="gate-report.json z `gate`; w aplikacji z częściami domyślnie <część>/gate-report.json",
    )
    parser.add_argument(
        "--incoming", type=Path, help=f"skrzynka przyjęć (domyślnie <{RELEASES_VARIABLE}>/incoming)"
    )
    parser.add_argument(
        "--published", type=Path, help=f"plik published.jsonl (albo {PUBLISHED_VARIABLE})"
    )
    return parser


def main_artifact(argv: Sequence[str]) -> int:
    if not argv or argv[0] != "build":
        print(
            "Użycie: nexus-releases artifact build [--report <plik>] [--directory <kod aplikacji>]",
            file=sys.stderr,
        )
        return 2
    arguments = _artifact_parser().parse_args(list(argv[1:]))
    try:
        incoming = arguments.incoming or (
            required_path(None, RELEASES_VARIABLE, "katalog wydań") / "incoming"
        )
        request = BuildRequest(
            directory=arguments.directory,
            report=arguments.report,
            incoming=incoming,
            published=arguments.published or optional_path(PUBLISHED_VARIABLE),
        )
        print(build_artifact(request))
    except ReleaseError as error:
        print(str(error), file=sys.stderr)
        return error.exit_code
    return 0


def _accept_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus-releases accept", description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--all", action="store_true", help="wszystkie przesyłki z incoming/ready")
    target.add_argument("directory", nargs="?", type=Path, help="jedna przesyłka")
    parser.add_argument(
        "--published", type=Path, help=f"plik published.jsonl (albo {PUBLISHED_VARIABLE})"
    )
    return parser


def _intake_settings(arguments: argparse.Namespace) -> IntakeSettings:
    releases = required_path(None, RELEASES_VARIABLE, "katalog wydań")
    sources = required_path(None, SOURCES_VARIABLE, "katalog repozytoriów źródłowych")
    return IntakeSettings(
        releases=releases,
        locks=required_path(None, LOCKS_VARIABLE, "katalog blokad"),
        key=required_path(None, SIGNING_KEY_VARIABLE, "klucz podpisu wydań"),
        password_file=required_path(None, SIGNING_PASSWORD_VARIABLE, "plik hasła klucza podpisu"),
        public_key=optional_path(PUBLIC_KEY_VARIABLE) or releases / "keys" / "release-signing.pub",
        checks=default_checks(
            releases, sources, arguments.published or optional_path(PUBLISHED_VARIABLE)
        ),
        log=ReleaseLog(releases / "log"),
    )


def main_accept(argv: Sequence[str]) -> int:
    arguments = _accept_parser().parse_args(list(argv))
    try:
        settings = _intake_settings(arguments)
        results = (
            accept_all(settings.releases / "incoming", settings)
            if arguments.all
            else [accept_one(arguments.directory, settings)]
        )
    except ReleaseError as error:
        print(str(error), file=sys.stderr)
        return error.exit_code
    if results:
        print(describe(results))
    return 0

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
