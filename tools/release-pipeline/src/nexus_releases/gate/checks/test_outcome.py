# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/test_outcome.py
# Responsibility:   Implements test_outcome.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wynik jednego przebiegu testów repozytorium (wspólny dla kontroli „Testy”, „Liczba testów” i „Pokrycie”)."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from ..context import Context

SUITE_RUNS_KEY = "suite_runs"
RESERVED_CORES = 8


@dataclass
class SuiteRun:
    language: str
    collected: int
    explicitly_deselected: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    xfail: int = 0
    xpass: int = 0
    deselected_in_result: int | None = None
    code: int = 0
    output: str = ""
    coverage: float | None = None
    notes: list[str] = field(default_factory=list)
    failed_tests: list[str] = field(default_factory=list)

    @property
    def executed(self) -> int:
        return self.passed + self.failed + self.skipped + self.xfail + self.xpass


def suite_runs(context: Context) -> list[SuiteRun]:
    return context.shared.setdefault(SUITE_RUNS_KEY, [])


def xdist_workers() -> int:
    """`-n` pytest-xdist: rdzenie minus 8 (zostają dla pozostałych zadań), co najmniej 1."""
    requested = os.environ.get("PYTEST_XDIST_N")
    if requested:
        return max(1, int(requested))
    return max(1, (os.cpu_count() or 1) - RESERVED_CORES)


def sum_counts(text: str, names: tuple[str, ...]) -> dict[str, int]:
    """Z fragmentu `3 passed, 1 failed` buduje słownik nazwa -> liczba (sumuje powtórzenia)."""
    counts: dict[str, int] = {}
    for count, name in re.findall(r"(\d+) ([a-z]+)", text):
        if name in names:
            counts[name] = counts.get(name, 0) + int(count)
    return counts

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
