# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Repozytorium próbne zakładane w katalogu tymczasowym."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from nexus_releases.gate.engine import run_gate
from nexus_releases.gate.result import Report

BASE_RELEASE = """\
id = "sample"
layer = "free"
kinds = ["service"]
profiles = {profiles}
"""

RepositoryFactory = Callable[..., Path]


def git(directory: Path, *arguments: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org", *arguments],
        cwd=directory,
        check=True,
        capture_output=True,
    )


def release(profiles: list[str], extra: str = "") -> str:
    text = "[" + ", ".join(f'"{profile}"' for profile in profiles) + "]"
    return BASE_RELEASE.format(profiles=text) + extra


@pytest.fixture
def create_repository(tmp_path: Path) -> RepositoryFactory:
    """Zakłada repozytorium git z plikami i jednym commitem."""
    counter = 0

    def create(files: dict[str, str], profiles: list[str] | None = None, extra: str = "") -> Path:
        nonlocal counter
        counter += 1
        directory = tmp_path / f"repo{counter}"
        directory.mkdir()
        all_files = {"nexus-release.toml": release(profiles or ["shell"], extra)} | files
        for name, content in all_files.items():
            file = directory / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(content, encoding="utf-8")
        git(directory, "init", "-q", "-b", "main")
        git(directory, "add", "-A")
        git(directory, "commit", "-q", "-m", "stan początkowy")
        return directory

    return create


@pytest.fixture
def run_checks() -> Callable[..., Report]:
    """Uruchamia wybrane kontrole na repozytorium próbnym i zwraca raport."""

    def run_selected(repo: Path, *numbers: int, **options: object) -> Report:
        return run_gate(repo, numbers=set(numbers), **options)  # type: ignore[arg-type]

    return run_selected


def check_result(report: Report, number: int) -> str:
    return next(entry.result for entry in report.checks if entry.number == number)


def check_notes(report: Report, number: int) -> str:
    return " | ".join(next(entry.notes for entry in report.checks if entry.number == number))


def generate(directory: Path, command: list[str], files: dict[str, str], file: str) -> str:
    """Zwraca treść pliku blokady wygenerowanego narzędziem w katalogu tymczasowym."""
    directory.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (directory / name).write_text(content, encoding="utf-8")
    subprocess.run(command, cwd=directory, check=True, capture_output=True)
    return (directory / file).read_text(encoding="utf-8")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
