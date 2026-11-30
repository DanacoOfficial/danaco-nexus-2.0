# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Polecenia `nexus-releases artifact build` i `nexus-releases accept`."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from .artifact import BuildRequest, build_artifact
from .errors import BladWydania
from .events import ReleaseLog
from .intake import IntakeSettings, accept_all, accept_one, default_checks, describe

PROJECT_ROOT = Path("/danaco-nexus/danaco-projects/danaco-nexus-2.0")
SECRETS_DIRECTORY = Path("/etc/danaco/secrets/danaco-nexus-2.0/pipeline")
DEFAULT_RELEASES = PROJECT_ROOT / "environments" / "pipeline" / "wydania"
DEFAULT_LOCKS = PROJECT_ROOT / "environments" / "pipeline" / "locks"
DEFAULT_PUBLISHED = PROJECT_ROOT / "environments" / "pipeline" / "rejestry" / "published.jsonl"
SIGNING_KEY = SECRETS_DIRECTORY / "secrets" / "release-signing.key"
SIGNING_PASSWORD = SECRETS_DIRECTORY / "secrets" / "release-signing.password"
PUBLIC_KEY = DEFAULT_RELEASES / "keys" / "release-signing.pub"
RELEASES_VARIABLE = "NEXUS_RELEASES_DIR"
LOCKS_VARIABLE = "NEXUS_LOCKS_DIR"


def _from_variable(name: str, default: Path) -> Path:
    return Path(os.environ[name]) if os.environ.get(name) else default


def _artifact_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus-releases artifact build", description=__doc__)
    parser.add_argument(
        "--directory",
        type=Path,
        default=Path.cwd(),
        help="kod/ aplikacji (repozytorium wewnętrzne)",
    )
    parser.add_argument(
        "--report",
        type=Path,
        help="gate-report.json z `gate`; w aplikacji z częściami domyślnie <część>/gate-report.json",
    )
    parser.add_argument("--incoming", type=Path, help="skrzynka przyjęć (releases/incoming)")
    parser.add_argument("--published", type=Path, help="environments/pipeline/rejestry/published.jsonl")
    return parser


def main_artifact(argv: Sequence[str]) -> int:
    if not argv or argv[0] != "build":
        print(
            "Użycie: nexus-releases artifact build [--report <plik>] [--directory <kod aplikacji>]",
            file=sys.stderr,
        )
        return 2
    arguments = _artifact_parser().parse_args(list(argv[1:]))
    releases = _from_variable(RELEASES_VARIABLE, DEFAULT_RELEASES)
    request = BuildRequest(
        directory=arguments.directory,
        report=arguments.report,
        incoming=arguments.incoming or releases / "incoming",
        published=arguments.published or DEFAULT_PUBLISHED,
    )
    try:
        print(build_artifact(request))
    except BladWydania as error:
        print(str(error), file=sys.stderr)
        return error.kod_wyjscia
    return 0


def _accept_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus-releases accept", description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--all", action="store_true", help="wszystkie przesyłki z incoming/ready")
    target.add_argument("directory", nargs="?", type=Path, help="jedna przesyłka")
    parser.add_argument("--published", type=Path, help="environments/pipeline/rejestry/published.jsonl")
    return parser


def main_accept(argv: Sequence[str]) -> int:
    arguments = _accept_parser().parse_args(list(argv))
    releases = _from_variable(RELEASES_VARIABLE, DEFAULT_RELEASES)
    settings = IntakeSettings(
        releases=releases,
        locks=_from_variable(LOCKS_VARIABLE, DEFAULT_LOCKS),
        key=SIGNING_KEY,
        password_file=SIGNING_PASSWORD,
        public_key=PUBLIC_KEY,
        checks=default_checks(releases, PROJECT_ROOT, arguments.published or DEFAULT_PUBLISHED),
        log=ReleaseLog(releases / "log"),
    )
    try:
        results = (
            accept_all(releases / "incoming", settings)
            if arguments.all
            else [accept_one(arguments.directory, settings)]
        )
    except BladWydania as error:
        print(str(error), file=sys.stderr)
        return error.kod_wyjscia
    if results:
        print(describe(results))
    return 0
