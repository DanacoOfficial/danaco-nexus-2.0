# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/application.py
# Responsibility:   Implements application.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Aplikacja jako jednostka wydania (rozstrzygnięcie „Wydanie całej aplikacji”): deklaracja z
korzenia `kod/` i jej części.

Aplikacja ma jedno repozytorium wewnętrzne `<element>/kod` i jedną wersję. `nexus-release.toml`
w korzeniu `kod/` deklaruje wydanie; gdy ma pole `parts`, każda część (podkatalog z własnym
`nexus-release.toml` i własną kontrolą jakości) trafia do artefaktu w podkatalogu o tej samej
nazwie.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import ReleaseError
from .gate.config import load_release

GATE_REPORT = "gate-report.json"
#: Pola deklaracji, które w aplikacji z częściami składa się z deklaracji części.
MERGED_LISTS = ("kinds", "profiles")


@dataclass(frozen=True)
class Part:
    name: str
    directory: Path
    release: dict[str, Any]

    def prefixed(self, path: str) -> str:
        return f"{self.name}/{path}" if self.name else path


@dataclass(frozen=True)
class Application:
    directory: Path
    release: dict[str, Any]
    parts: tuple[Part, ...]


def _merged_release(root: dict[str, Any], parts: list[Part]) -> dict[str, Any]:
    release = dict(root)
    for field in MERGED_LISTS:
        values = list(root.get(field, []))
        for part in parts:
            values += [v for v in part.release.get(field, []) if v not in values]
        release[field] = values
    provides: dict[str, Any] = {}
    requires: dict[str, Any] = {}
    migrations: list[dict[str, Any]] = []
    accessibility: list[str] = []
    for part in parts:
        contracts = part.release.get("contracts", {})
        provides |= contracts.get("provides", {})
        requires |= contracts.get("requires", {})
        migrations += [
            {**m, "file": part.prefixed(str(m.get("file", "")))}
            for m in part.release.get("migrations", [])
        ]
        accessibility += part.release.get("accessibility", {}).get("paths", [])
    release["contracts"] = {"provides": provides, "requires": requires}
    release["migrations"] = migrations
    if accessibility:
        release["accessibility"] = {"paths": accessibility}
    return release


def load_application(directory: Path) -> Application:
    """Deklaracja wydania z korzenia `kod/`; bez `parts` aplikacja jest jedną częścią
    (korzeniem)."""
    directory = directory.resolve()
    root = load_release(directory)
    names = root.get("parts")
    if not names:
        return Application(directory, root, (Part("", directory, root),))
    parts = []
    for name in names:
        part_directory = directory / name
        if not (part_directory / "nexus-release.toml").is_file():
            raise ReleaseError(f"część {name}: brak {name}/nexus-release.toml")
        parts.append(Part(name, part_directory, load_release(part_directory)))
    return Application(directory, _merged_release(root, parts), tuple(parts))


def _number_counts(entries: list[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, Any] = {}
    for entry in entries:
        for name, value in entry.get("counts", {}).items():
            if isinstance(value, bool):
                counts[name] = counts.get(name, True) and value
            elif isinstance(value, int | float):
                counts[name] = counts.get(name, 0) + value
            else:
                counts.setdefault(name, value)
    return counts


def combine_reports(reports: list[dict[str, Any]]) -> dict[str, Any]:
    """Jeden raport aplikacji z raportów części: zielony, gdy zielone są wszystkie części.

    Kontrola jest zielona, gdy jest zielona w każdej części, w której wystąpiła; liczniki się
    sumuje.
    """
    if len(reports) == 1:
        return reports[0]
    numbers = sorted({int(c["number"]) for r in reports for c in r.get("checks", [])})
    checks = []
    for number in numbers:
        entries = [c for r in reports for c in r.get("checks", []) if int(c["number"]) == number]
        results = {e.get("result") for e in entries}
        result = (
            "green"
            if results <= {"green", "skipped"} and "green" in results
            else ("skipped" if results == {"skipped"} else "red")
        )
        checks.append(
            {
                **entries[0],
                "result": result,
                "counts": _number_counts(entries),
                "notes": [n for e in entries for n in e.get("notes", [])],
            }
        )
    first = reports[0]
    green = all(r.get("result") == "green" for r in reports)
    commits = {r.get("commit") for r in reports}
    return {
        **first,
        "result": "green" if green else "red",
        "commit": first.get("commit") if len(commits) == 1 else None,
        "preview": any(r.get("preview") for r in reports),
        "event": first.get("event") if len({r.get("event") for r in reports}) == 1 else None,
        "checks": checks,
    }

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
