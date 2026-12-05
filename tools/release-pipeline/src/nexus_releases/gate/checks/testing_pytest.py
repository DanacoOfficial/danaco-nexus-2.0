# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/testing_pytest.py
# Responsibility:   Implements testing_pytest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Przebieg pytest: zbieranie, wykonanie z xdist i pokryciem, odczyt podsumowania."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..context import Context
from ..run import run_command
from .commands import tail
from .test_outcome import SuiteRun, sum_counts, xdist_workers

RESULTS = ("passed", "failed", "skipped", "xfailed", "xpassed", "error", "errors", "deselected")
COLLECTED = re.compile(r"(\d+)(?:/\d+)? tests? collected")
FAILED_LINE = re.compile(r"^(?:FAILED|ERROR) (\S+)", re.MULTILINE)
SUMMARY_COUNTS = re.compile(
    r"\d+ (?:passed|failed|skipped|error|errors|deselected|xfailed|xpassed)"
)


def interpreter(context: Context) -> str:
    """Funkcja zwraca środowisko repozytorium (`.venv`) albo pytest serwera."""
    local = context.directory / ".venv" / "bin" / "python"
    return str(local) if local.is_file() else "python3"


def _has_module(context: Context, python: str, module: str) -> bool:
    return run_command([python, "-c", f"import {module}"], context.directory, limit_s=60).ok


def explicitly_deselected(context: Context) -> list[str]:
    return list(context.release.get("tests", {}).get("deselect", []))


def collected_count(output: str) -> int | None:
    for line in reversed(output.splitlines()):
        hit = COLLECTED.search(line)
        if hit:
            return int(hit.group(1))
    return None


def summary(output: str) -> dict[str, int]:
    """Funkcja zwraca liczby z ostatniego wiersza podsumowania pytest (`-q` i zwykłego)."""
    for line in reversed(output.splitlines()):
        line = line.strip()
        if " in " in line and SUMMARY_COUNTS.search(line):
            return sum_counts(line.split(" in ")[0], RESULTS)
    return {}


def _options(context: Context, python: str) -> list[str]:
    options = ["-p", "no:cacheprovider", "-q", "-rfE"]
    if _has_module(context, python, "xdist"):
        options += ["-n", str(xdist_workers()), "--dist", "loadgroup"]
    return options


def failed_tests(output: str) -> list[str]:
    """Funkcja zwraca identyfikatory niezaliczonych testów z krótkiego podsumowania pytest
    (-rfE)."""
    return list(dict.fromkeys(FAILED_LINE.findall(output)))


def _coverage(context: Context, file: Path) -> float | None:
    if not file.is_file():
        return None
    return float(json.loads(file.read_text(encoding="utf-8"))["totals"]["percent_covered"])


def run_pytest(context: Context) -> SuiteRun:
    python = interpreter(context)
    deselected = explicitly_deselected(context)
    collection = run_command(
        [
            python,
            "-m",
            "pytest",
            "--collect-only",
            "-q",
            "-p",
            "no:cacheprovider",
            "-o",
            "addopts=",
        ],
        context.directory,
        limit_s=context.test_timeout_s,
        env={"PYTEST_ADDOPTS": ""},
    )
    collected = collected_count(collection.output)
    if collected is None:
        suite_run = SuiteRun("python", 0, len(deselected), code=collection.code)
        suite_run.notes.append(
            f"pytest --collect-only (kod {collection.code}): {tail(collection.output)}"
        )
        return suite_run
    report = context.work_dir / "coverage-pytest.json"
    options = _options(context, python)
    if _has_module(context, python, "pytest_cov"):
        options += ["--cov", f"--cov-report=json:{report}", "--cov-report="]
    for entry in deselected:
        options += ["--deselect", entry]
    result = run_command(
        [python, "-m", "pytest", *options],
        context.directory,
        limit_s=context.test_timeout_s,
        env={"PYTHONDONTWRITEBYTECODE": "1"},
    )
    counts = summary(result.output)
    suite_run = SuiteRun(
        "python",
        collected,
        len(deselected),
        passed=counts.get("passed", 0),
        failed=counts.get("failed", 0) + counts.get("error", 0) + counts.get("errors", 0),
        skipped=counts.get("skipped", 0),
        xfail=counts.get("xfailed", 0),
        xpass=counts.get("xpassed", 0),
        deselected_in_result=counts.get("deselected") if "deselected" in counts else None,
        code=result.code,
        output=tail(result.output),
        coverage=_coverage(context, report),
        failed_tests=failed_tests(result.output),
    )
    if not counts:
        suite_run.notes.append(
            f"pytest: brak wiersza podsumowania (kod {result.code}): {suite_run.output}"
        )
    return suite_run

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
