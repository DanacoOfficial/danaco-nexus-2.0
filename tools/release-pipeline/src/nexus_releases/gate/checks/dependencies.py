# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/dependencies.py
# Responsibility:   Implements dependencies.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole „Blokady zależności aktualne” i „Podatności zależności”: aktualność blokad zależności i
podatności z bazy OSV."""

from __future__ import annotations

import json
import tomllib
from datetime import UTC, date, datetime
from pathlib import Path

from ..context import Context
from ..locks import LOCKFILE_NAMES
from ..registry import check
from ..result import Outcome
from ..run import run_command, tool_version

NO_PACKAGES_CODE = 128

#: Każda krotka zawiera profil, plik wskazujący katalog projektu i polecenie sprawdzające blokadę.
LOCK_COMMANDS = (
    ("python", "uv.lock", ("uv", "lock", "--check")),
    ("node", "pnpm-lock.yaml", ("pnpm", "install", "--frozen-lockfile")),
    ("node", "package-lock.json", ("npm", "ci", "--no-audit", "--no-fund")),
    ("go", "go.mod", ("go", "mod", "verify")),
    ("rust", "Cargo.lock", ("cargo", "metadata", "--locked", "--format-version", "1")),
)


def named_files(context: Context, name: str) -> list[Path]:
    return [file for file in context.tracked(f"*{name}") if file.name == name]


def lockfiles(context: Context) -> list[Path]:
    return sorted(file for name in LOCKFILE_NAMES for file in named_files(context, name))


@check(4, "Blokady zależności aktualne", profiles={"python", "node", "go", "rust"})
def locks_current(context: Context) -> Outcome:
    notes: list[str] = []
    checked = 0
    for profile, file, command in LOCK_COMMANDS:
        if profile not in context.profiles:
            continue
        for marker in named_files(context, file):
            checked += 1
            result = run_command(command, marker.parent, limit_s=context.test_timeout_s)
            if not result.ok:
                location = context.relative(marker.parent) or "."
                notes.append(f"{' '.join(command)} w {location}: {result.output.strip()[-300:]}")
    return Outcome.from_notes("uv, pnpm, npm, go, cargo", notes, checked=checked)


def _exception_notes(context: Context) -> list[str]:
    """Wyjątek osv-scanner.toml musi mieć powód i termin `ignoreUntil` w przyszłości."""
    today = datetime.now(UTC).date()
    notes = []
    for file in named_files(context, "osv-scanner.toml"):
        config = tomllib.loads(file.read_text(encoding="utf-8"))
        for exception in config.get("IgnoredVulns", []):
            label = f"{context.relative(file)}: wyjątek {exception.get('id', '?')}"
            deadline = exception.get("ignoreUntil")
            if not str(exception.get("reason", "")).strip():
                notes.append(f"{label} bez `reason`")
            if not isinstance(deadline, date):
                notes.append(f"{label} bez `ignoreUntil`")
            elif deadline < today:
                notes.append(f"{label} po terminie {deadline}")
    return notes


def _vulnerability_count(report: Path) -> int:
    if not report.is_file():
        return 0
    results = json.loads(report.read_text(encoding="utf-8")).get("results", [])
    return len(
        {
            (package["package"]["name"], package["package"]["version"], vulnerability["id"])
            for result in results
            for package in result.get("packages", [])
            for vulnerability in package.get("vulnerabilities", [])
        }
    )


def _no_packages(output: str, code: int) -> bool:
    """Program osv-scanner kończy się kodem 128, gdy wszystkie blokady są puste (brak pakietów)."""
    return code == NO_PACKAGES_CODE and "No package sources found" in output


@check(5, "Podatności zależności")
def vulnerabilities(context: Context) -> Outcome:
    locks = lockfiles(context)
    notes = _exception_notes(context)
    version = tool_version("osv-scanner", context.directory)
    if not locks:
        return Outcome.from_notes("osv-scanner", notes, version, locks=0, vulnerabilities=0)
    report = context.work_dir / "osv.json"
    command = ["osv-scanner", "scan", "source", "--format", "json", "--output-file", str(report)]
    for file in locks:
        command += ["-L", context.relative(file)]
    result = run_command(command, context.directory)
    scanned = sum(1 for line in result.output.splitlines() if line.startswith("Scanned "))
    found = _vulnerability_count(report)
    if found:
        notes.append(f"osv-scanner: {found} podatności spoza osv-scanner.toml")
    elif result.code not in (0, 1) and not _no_packages(result.output, result.code):
        notes.append(
            f"osv-scanner zakończył się kodem {result.code}: {result.output.strip()[-300:]}"
        )
    if scanned != len(locks):
        notes.append(f"przeskanowano {scanned} z {len(locks)} plików blokad")
    return Outcome.from_notes(
        "osv-scanner", notes, version, locks=len(locks), vulnerabilities=found
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
