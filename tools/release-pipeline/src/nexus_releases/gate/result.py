# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/result.py
# Responsibility:   Implements result.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wynik kontroli i raport kontroli jakości (`gate-report.json`)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

REPORT_SCHEMA = "https://danaco-nexus.pl/schematy/gate-report/1.json"

GREEN = "green"
RED = "red"
SKIPPED = "skipped"

Counts = dict[str, int | str | bool]


@dataclass
class Outcome:
    """To, co zwraca funkcja kontroli; silnik dokłada numer, nazwę i czas."""

    result: str
    tool: str
    tool_version: str = ""
    counts: Counts = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    @classmethod
    def green(cls, tool: str, version: str = "", **counts: int | str | bool) -> Outcome:
        return cls(GREEN, tool, version, dict(counts))

    @classmethod
    def red(
        cls, tool: str, notes: list[str], version: str = "", **counts: int | str | bool
    ) -> Outcome:
        return cls(RED, tool, version, dict(counts), list(notes))

    @classmethod
    def from_notes(
        cls,
        tool: str,
        notes: list[str],
        version: str = "",
        *,
        warnings: list[str] | None = None,
        **counts: int | str | bool,
    ) -> Outcome:
        """Zielona bez uwag, czerwona z uwagami; ostrzeżenia nie zmieniają wyniku."""
        warned = [f"ostrzeżenie: {text}" for text in warnings or []]
        if notes:
            return cls.red(tool, notes + warned, version, **counts)
        result = cls.green(tool, version, **counts)
        result.notes = warned
        return result

    @classmethod
    def skipped(cls, reason: str) -> Outcome:
        return cls(SKIPPED, "-", notes=[reason])


@dataclass
class CheckResult:
    number: int
    name: str
    tool: str
    tool_version: str
    result: str
    counts: Counts
    time_s: float
    notes: list[str]


@dataclass
class Report:
    profiles: list[str]
    event: str
    preview: bool
    free_list_version: str
    checks: list[CheckResult] = field(default_factory=list)
    commit: str = ""

    @property
    def green(self) -> bool:
        return all(entry.result != RED for entry in self.checks)

    def red(self) -> list[CheckResult]:
        return [entry for entry in self.checks if entry.result == RED]

    def save(self, path: Path) -> None:
        data = {
            "schema": REPORT_SCHEMA,
            "profiles": self.profiles,
            "event": self.event,
            "preview": self.preview,
            "commit": self.commit,
            "free_list_version": self.free_list_version,
            "result": GREEN if self.green else RED,
            "checks": [asdict(entry) for entry in self.checks],
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
