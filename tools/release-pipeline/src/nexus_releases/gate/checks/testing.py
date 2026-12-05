# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/testing.py
# Responsibility:   Implements testing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole „Testy”, „Liczba testów” i „Pokrycie”: testy, liczba testów i pokrycie."""

from __future__ import annotations

import json
from collections.abc import Callable

from ...versions import RELEASE_MANIFEST_NAME
from ..context import Context
from ..registry import check
from ..result import Outcome
from .base_version import BASE_CHANNEL, base_version_directory
from .test_outcome import SuiteRun, suite_runs
from .testing_other import run_cargo, run_go, run_node
from .testing_pytest import run_pytest

TEST_PROFILES = {"python", "node", "go", "rust"}
RUNNERS: dict[str, Callable[[Context], SuiteRun]] = {
    "python": run_pytest,
    "node": run_node,
    "go": run_go,
    "rust": run_cargo,
}
ALLOWED_COVERAGE_DROP = 0.5
COVERAGE_PROFILES = {"python", "node", "go"}


@check(16, "Testy", profiles=TEST_PROFILES)
def tests(context: Context) -> Outcome:
    notes: list[str] = []
    passed = 0
    for profile in sorted(context.profiles & TEST_PROFILES):
        suite_run = RUNNERS[profile](context)
        suite_runs(context).append(suite_run)
        passed += suite_run.passed
        notes += suite_run.notes
        if suite_run.failed:
            names = ", ".join(suite_run.failed_tests) or "nazwy niedostępne"
            notes.append(f"{suite_run.language}: niezaliczone testy: {suite_run.failed}: {names}")
        elif suite_run.code != 0 and not suite_run.notes:
            notes.append(
                f"{suite_run.language}: testy zakończone kodem {suite_run.code}: {suite_run.output}"
            )
        if not suite_run.notes and suite_run.collected == 0:
            notes.append(f"{suite_run.language}: brak testów w repozytorium")
    return Outcome.from_notes(
        "pytest, vitest, node --test, go test, cargo test",
        notes,
        passed=passed,
        full_run=True,
        testmon=False,
    )


def _describe_counts(suite_run: SuiteRun) -> str:
    return (
        f"{suite_run.language}: zebrane {suite_run.collected}, odznaczone jawnie {suite_run.explicitly_deselected}, "
        f"wykonane {suite_run.executed}"
    )


def _count_notes(suite_run: SuiteRun) -> list[str]:
    expected = suite_run.collected - suite_run.explicitly_deselected
    notes = []
    if suite_run.executed != expected:
        notes.append(f"{_describe_counts(suite_run)}; oczekiwano {expected}")
    in_result = suite_run.deselected_in_result
    if in_result is not None and in_result != suite_run.explicitly_deselected:
        notes.append(
            f"{suite_run.language}: odznaczone w wyniku {in_result}, jawnie {suite_run.explicitly_deselected}"
        )
    return notes


@check(17, "Liczba testów", profiles=TEST_PROFILES)
def count_tests(context: Context) -> Outcome:
    all_items = suite_runs(context)
    if not all_items:
        return Outcome.red("liczba testów", ["brak przebiegu testów (kontrola „Testy”)"])
    notes = [note for suite_run in all_items for note in _count_notes(suite_run)]
    return Outcome.from_notes(
        "liczba testów",
        notes,
        collected=sum(p.collected for p in all_items),
        deselected=sum(p.explicitly_deselected for p in all_items),
        executed=sum(p.executed for p in all_items),
    )


def base_coverage(context: Context, language: str) -> float | None:
    """Funkcja zwraca pokrycie wersji z kanału `internal`: `gate.coverage.<język>` jej manifestu."""
    version = base_version_directory(context)
    if version is None:
        return None
    manifest = version / RELEASE_MANIFEST_NAME
    if not manifest.is_file():
        return None
    value = json.loads(manifest.read_text(encoding="utf-8")).get("gate", {}).get("coverage", {})
    return float(value[language]) if language in value else None


@check(18, "Pokrycie", profiles=COVERAGE_PROFILES)
def coverage(context: Context) -> Outcome:
    notes: list[str] = []
    counts: dict[str, int | str | bool] = {}
    for suite_run in suite_runs(context):
        if suite_run.language not in COVERAGE_PROFILES:
            continue
        if suite_run.coverage is None:
            notes.append(f"{suite_run.language}: brak pomiaru pokrycia")
            continue
        counts[f"coverage_{suite_run.language}"] = round(suite_run.coverage, 2)
        baseline = base_coverage(context, suite_run.language)
        if baseline is not None and suite_run.coverage < baseline - ALLOWED_COVERAGE_DROP:
            notes.append(
                f"{suite_run.language}: pokrycie {suite_run.coverage:.2f}% spadło poniżej "
                f"{baseline:.2f}% (kanał {BASE_CHANNEL}, dozwolone {ALLOWED_COVERAGE_DROP} pkt proc.)"
            )
    return Outcome.from_notes("coverage, vitest, go cover", notes, **counts)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
