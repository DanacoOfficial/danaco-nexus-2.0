# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/repository/create.py
# Responsibility:   Implements create.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zakładanie szkieletu repozytorium wewnętrznego `kod/` (`repository create`).

Repozytorium jest lokalne, bez zdalnego (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0” w
`dokumentacja/overview.md`).
Istniejący katalog, na przykład `kod/` z samym README, przyjmuje się z jego plikami: brakujące pliki
szablonu są dopisywane, a pliki już obecne zostają bez zmian.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..errors import UsageError
from ..gate.run import run_command
from .registry import RepositoryEntry
from .template import render, skeleton_files, uses_python, variables

STEP_LIMIT_S = 300
COMMIT_MESSAGE = "Szkielet repozytorium z szablonu"
#: Blokady zależności zakłada się tylko wtedy, gdy repozytorium ich nie ma.
LOCK_STEPS = (
    ("uv.lock", ["uv", "lock"]),
    ("pnpm-lock.yaml", ["pnpm", "install", "--lockfile-only"]),
)


def _step(command: list[str], directory: Path, what: str) -> None:
    result = run_command(command, directory, limit_s=STEP_LIMIT_S)
    if not result.ok:
        raise UsageError(f"{what} nie powiodło się: {result.output.strip()}")


def _write_missing(directory: Path, files: dict[str, str]) -> list[str]:
    written = []
    for name, text in files.items():
        target = directory / name
        if target.exists() or target.is_symlink():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        written.append(name)
    return written


def _create_locks(directory: Path, python: bool) -> list[str]:
    created = []
    for name, command in LOCK_STEPS:
        if name == "uv.lock" and not python:
            continue
        if not (directory / name).exists():
            _step(command, directory, " ".join(command))
            created.append(name)
    return created


def create_repository(
    entry: RepositoryEntry,
    directory: Path,
    *,
    tool_versions: dict[str, Any],
    template: Path,
) -> list[str]:
    """Dopisuje brakujące pliki szkieletu i blokady, zatwierdza je commitem; zwraca dopisane
    pliki."""
    if directory.exists() and not directory.is_dir():
        raise UsageError(f"{directory} nie jest katalogiem.")
    files = skeleton_files(entry, render(template, variables(entry, tool_versions)))
    directory.mkdir(parents=True, exist_ok=True)
    written = _write_missing(directory, files)
    if not (directory / ".git").exists():
        _step(["git", "init", "-q", "-b", "main"], directory, "git init")
    added = written + _create_locks(directory, uses_python(entry))
    if added:
        _step(["git", "add", "--", *added], directory, "git add")
        # Commit obejmuje tylko dopisane pliki: zmiany przygotowane wcześniej w indeksie zostają.
        # poza commitem
        commit = ["git", "commit", "-q", "-m", COMMIT_MESSAGE, "--", *added]
        _step(commit, directory, "git commit")
    return added

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
