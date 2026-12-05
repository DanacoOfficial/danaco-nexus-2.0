# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/build.py
# Responsibility:   Implements build.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole „Budowa”, „Skan artefaktu” i „SBOM”: budowa, skan artefaktu (trivy) i SBOM (syft)."""

from __future__ import annotations

import json
import shlex
import shutil
from pathlib import Path
from typing import Any

from ...errors import ReleaseError
from ..context import Context
from ..locks import read_lockfile
from ..registry import check
from ..result import Outcome
from ..run import run_command, tool_version
from .commands import tail
from .dependencies import lockfiles

ARTIFACT_KEY = "artifact"
BUILD_TIMEOUT_S = 3600


def _tree_state(context: Context) -> set[str]:
    result = run_command(["git", "status", "--porcelain", "--", "."], context.directory, limit_s=60)
    return {line for line in result.output.splitlines() if line.strip()}


@check(24, "Budowa")
def build(context: Context) -> Outcome:
    command = context.release.get("build", {}).get("command")
    if not command:
        return Outcome.skipped("brak [build] command")
    before = _tree_state(context)
    result = run_command(shlex.split(command), context.directory, limit_s=BUILD_TIMEOUT_S)
    notes = []
    if not result.ok:
        notes.append(f"{command} (kod {result.code}): {tail(result.output, 800)}")
    changes = sorted(_tree_state(context) - before)
    if changes:
        notes.append("budowa zmieniła drzewo robocze: " + "; ".join(changes[:20]))
    return Outcome.from_notes(command.split()[0], notes, "", changes=len(changes))


def _copy(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, target, symlinks=True, dirs_exist_ok=True)
    else:
        shutil.copy2(source, target)


def copy_artifact(
    directory: Path, release: dict[str, Any], tracked: list[Path], target: Path
) -> None:
    """Funkcja zwraca zawartość artefaktu: ścieżki `[build] include` po budowie, a bez nich pliki
    śledzone."""
    entries = release.get("build", {}).get("include")
    if entries:
        for entry in entries:
            source = directory / entry
            if not source.exists():
                raise ReleaseError(f"[build] include: brak ścieżki {entry}")
            _copy(source, target / entry)
    else:
        for file in tracked:
            _copy(file, target / file.relative_to(directory).as_posix())


def artifact(context: Context) -> Path:
    """Funkcja buduje katalog artefaktu raz na przebieg kontroli jakości."""
    if ARTIFACT_KEY in context.shared:
        return context.shared[ARTIFACT_KEY]
    directory = context.work_dir / "artifact"
    copy_artifact(context.directory, context.release, context.tracked(), directory)
    context.shared[ARTIFACT_KEY] = directory
    return directory


@check(25, "Skan artefaktu", events=("push",))
def artifact_scan(context: Context) -> Outcome:
    command = [
        "trivy",
        "fs",
        "--scanners",
        "vuln,secret,misconfig",
        "--severity",
        "HIGH,CRITICAL",
    ]
    command += ["--ignore-unfixed", "--exit-code", "1", "--quiet", str(artifact(context))]
    result = run_command(command, context.directory)
    notes = [] if result.ok else [f"trivy (kod {result.code}): {tail(result.output, 1200)}"]
    return Outcome.from_notes("trivy", notes, tool_version("trivy", context.directory))


def _locked_package_count(context: Context) -> int:
    return sum(
        1 for file in lockfiles(context) for package in read_lockfile(file) if not package.local
    )


def _component_count(sbom: Path) -> int:
    return len(json.loads(sbom.read_text(encoding="utf-8")).get("components", []))


@check(26, "SBOM", events=("push",))
def sbom(context: Context) -> Outcome:
    file = context.work_dir / "sbom.cdx.json"
    result = run_command(
        ["syft", f"dir:{artifact(context)}", "-q", "-o", f"cyclonedx-json={file}"],
        context.directory,
    )
    version = tool_version("syft", context.directory, "version")
    if not file.is_file():
        return Outcome.red(
            "syft", [f"brak pliku SBOM (kod {result.code}): {tail(result.output)}"], version
        )
    components = _component_count(file)
    notes = []
    if components == 0 and _locked_package_count(context) > 0:
        notes.append("SBOM bez komponentów mimo niepustej blokady")
    return Outcome.from_notes("syft", notes, version, components=components)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
