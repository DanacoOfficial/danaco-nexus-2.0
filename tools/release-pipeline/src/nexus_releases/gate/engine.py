# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/engine.py
# Responsibility:   Implements engine.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Silnik kontroli jakości: dobór kontroli do profili, uruchomienie, raport, sprzątanie."""

from __future__ import annotations

import os
import shutil
import tempfile
import time
from collections.abc import Collection
from pathlib import Path

from ..errors import ReleaseError
from . import checks  # noqa: F401  (import rejestruje kontrole)
from .config import (
    DEFAULT_FREE_LIST,
    DEFAULT_TOOL_VERSIONS,
    load_free_list,
    load_release,
    load_tool_versions,
    select_profiles,
)
from .context import EVENTS, Context
from .registry import CHECKS, Check
from .result import RED, SKIPPED, CheckResult, Outcome, Report
from .run import run_command, terminate_processes
from .temporary import temporary_in_repository

CLEANUP_NUMBER = 27
CHECK_ERRORS = (ReleaseError, OSError, ValueError, KeyError, TypeError)


def _execute_check(check: Check, context: Context) -> CheckResult:
    start = time.monotonic()
    reason = check.skip_reason(context)
    if reason is not None:
        outcome = Outcome.skipped(reason)
    else:
        try:
            outcome = check.function(context)
        except CHECK_ERRORS as error:
            outcome = Outcome.red("kontrola-jakosci", [f"{type(error).__name__}: {error}"])
    return CheckResult(
        check.number,
        check.name,
        outcome.tool,
        outcome.tool_version,
        outcome.result,
        outcome.counts,
        round(time.monotonic() - start, 3),
        outcome.notes,
    )


def _order(numbers: Collection[int] | None) -> list[Check]:
    selected = [k for n, k in sorted(CHECKS.items()) if numbers is None or n in numbers]
    regular = [k for k in selected if k.number != CLEANUP_NUMBER]
    return regular + [k for k in selected if k.number == CLEANUP_NUMBER]


def _require_clean_tree(directory: Path) -> None:
    state = run_command(["git", "status", "--porcelain", "--", "."], directory, limit_s=60)
    if state.code != 0:
        raise ReleaseError(f"{directory} nie jest repozytorium git.")
    if state.output.strip():
        raise ReleaseError(
            "Drzewo robocze nie jest czyste; użyj --lokalnie, by uzyskać podgląd (podglad=tak)."
        )


def _head_commit(directory: Path) -> str:
    """Pełny skrót commita, na którym działa kontrola jakości; pusty poza repozytorium git."""
    head = run_command(["git", "rev-parse", "HEAD"], directory, limit_s=60)
    return head.output.strip() if head.code == 0 else ""


def run_gate(
    directory: Path,
    *,
    profiles: list[str] | None = None,
    event: str = "pr",
    local: bool = False,
    numbers: Collection[int] | None = None,
    tool_versions: Path = DEFAULT_TOOL_VERSIONS,
    free_list: Path = DEFAULT_FREE_LIST,
    published_jsonl: Path | None = None,
    test_timeout_s: int = 900,
    releases_dir: Path | None = None,
    report: Path | None = None,
) -> Report:
    if event not in EVENTS:
        raise ReleaseError(f"Zdarzenie spoza {', '.join(EVENTS)}.")
    directory = directory.resolve()
    release = load_release(directory)
    selected_profiles = select_profiles(release, profiles)
    items, list_checksum = load_free_list(free_list)
    if not local:
        _require_clean_tree(directory)
    work_dir = Path(tempfile.mkdtemp(prefix="nexus-gate-", dir=os.environ.get("RUNNER_TEMP")))
    context = Context(
        directory=directory,
        profiles=selected_profiles,
        release=release,
        event=event,
        local=local,
        work_dir=work_dir,
        tool_versions=load_tool_versions(tool_versions),
        free_list=items,
        published_jsonl=published_jsonl,
        test_timeout_s=test_timeout_s,
        temporary_before=temporary_in_repository(directory),
        releases_dir=releases_dir,
        platform_contracts=free_list.resolve().parent,
    )
    result = Report(
        sorted(selected_profiles), event, local, list_checksum, commit=_head_commit(directory)
    )
    try:
        for check in _order(numbers):
            result.checks.append(_execute_check(check, context))
    finally:
        terminate_processes()
        shutil.rmtree(work_dir, ignore_errors=True)
    if report is not None:
        result.save(report)
    return result


def summary(report: Report) -> str:
    lines = []
    for entry in report.checks:
        if entry.result == SKIPPED:
            continue
        marker = "CZERWONA" if entry.result == RED else "zielona"
        lines.append(f"{entry.number:>2} {entry.name}: {marker} ({entry.time_s:.1f} s)")
        lines.extend(f"     - {note}" for note in entry.notes[:20])
    lines.append("Kontrola jakości: " + ("zielona" if report.green else "CZERWONA"))
    return "\n".join(lines)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
