# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/cli.py
# Responsibility:   Implements cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `nexus-releases gate [free-without-ai]`."""

from __future__ import annotations

import argparse
import os
import signal
import sys
from collections.abc import Sequence
from pathlib import Path

from ..environment import (
    PUBLISHED_VARIABLE,
    RELEASES_VARIABLE,
    TEST_TIMEOUT_VARIABLE,
    optional_path,
)
from ..errors import ReleaseError
from .config import DEFAULT_FREE_LIST, DEFAULT_TOOL_VERSIONS, PROFILES
from .engine import run_gate, summary

FREE_CHECK_NUMBER = 6
DEFAULT_TEST_TIMEOUT_S = 900


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus-releases gate", description=__doc__)
    parser.add_argument("action", nargs="?", choices=["free-without-ai"], help="tylko kontrola „Zależności Free bez AI”")
    parser.add_argument(
        "--directory", dest="directory", type=Path, default=Path.cwd(), help="katalog repozytorium"
    )
    parser.add_argument(
        "--profile", dest="profile", action="append", choices=PROFILES, help="może się powtarzać"
    )
    parser.add_argument(
        "--local", dest="local", action="store_true", help="podgląd bez wymogu czystego drzewa"
    )
    parser.add_argument(
        "--event", dest="event", choices=["pr", "push"], help="domyślnie z GITHUB_EVENT_NAME"
    )
    parser.add_argument("--checks", dest="checks", help="numery kontroli oddzielone przecinkami")
    parser.add_argument(
        "--report",
        dest="report",
        type=Path,
        help="plik raportu (domyślnie gate-report.json w bieżącym katalogu)",
    )
    parser.add_argument(
        "--tool-versions", dest="tool_versions", type=Path, default=DEFAULT_TOOL_VERSIONS
    )
    parser.add_argument("--free-list", dest="free_list", type=Path, default=DEFAULT_FREE_LIST)
    parser.add_argument(
        "--published", dest="published", type=Path, help=f"plik published.jsonl (albo {PUBLISHED_VARIABLE})"
    )
    parser.add_argument(
        "--releases",
        dest="releases_dir",
        type=Path,
        help=f"katalog rejestru wydań (albo {RELEASES_VARIABLE})",
    )
    return parser


def _event(requested: str | None) -> str:
    if requested:
        return requested
    return "push" if os.environ.get("GITHUB_EVENT_NAME") == "push" else "pr"


def _numbers(arguments: argparse.Namespace) -> set[int] | None:
    if arguments.action == "free-without-ai":
        return {FREE_CHECK_NUMBER}
    if not arguments.checks:
        return None
    return {int(number) for number in arguments.checks.split(",")}


def _exit_on_signal(number: int, _frame: object) -> None:
    raise SystemExit(128 + number)


def main(argv: Sequence[str]) -> int:
    arguments = _parser().parse_args(list(argv))
    signal.signal(signal.SIGTERM, _exit_on_signal)
    published = arguments.published or optional_path(PUBLISHED_VARIABLE)
    try:
        report = run_gate(
            arguments.directory,
            profiles=arguments.profile,
            event=_event(arguments.event),
            local=arguments.local,
            numbers=_numbers(arguments),
            tool_versions=arguments.tool_versions,
            free_list=arguments.free_list,
            published_jsonl=published,
            releases_dir=arguments.releases_dir or optional_path(RELEASES_VARIABLE),
            test_timeout_s=int(os.environ.get(TEST_TIMEOUT_VARIABLE, DEFAULT_TEST_TIMEOUT_S)),
            report=arguments.report or Path("gate-report.json"),
        )
    except ReleaseError as error:
        print(str(error), file=sys.stderr)
        return error.exit_code
    print(summary(report))
    return 0 if report.green else 1

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
