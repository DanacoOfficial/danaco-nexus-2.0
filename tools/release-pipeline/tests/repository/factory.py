# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/repository/factory.py
# Responsibility:   Implements factory.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pomocnik testów: repozytorium git ze szkieletu bez blokad (bez uruchamiania uv i pnpm)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from nexus_releases.gate.config import DEFAULT_TOOL_VERSIONS, load_tool_versions
from nexus_releases.repository.registry import RepositoryEntry, load_registry
from nexus_releases.repository.template import DEFAULT_TEMPLATE, render, skeleton_files, variables

IDENTITY = {
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
}


def git(directory: Path, *arguments: str) -> None:
    subprocess.run(
        ["git", *arguments],
        cwd=directory,
        check=True,
        capture_output=True,
        env={"PATH": os.environ["PATH"], "HOME": str(directory), **IDENTITY},
    )


def skeleton_repository(directory: Path, entry: RepositoryEntry | None = None) -> Path:
    """Funkcja tworzy repozytorium git z plikami szkieletu zatwierdzonymi jednym commitem."""
    entry = entry or load_registry()["identity"]
    values = variables(entry, load_tool_versions(DEFAULT_TOOL_VERSIONS))
    for name, text in skeleton_files(entry, render(DEFAULT_TEMPLATE, values)).items():
        (directory / name).parent.mkdir(parents=True, exist_ok=True)
        (directory / name).write_text(text, encoding="utf-8")
    git(directory, "init", "-q", "-b", "main")
    git(directory, "add", "-A")
    git(directory, "commit", "-q", "-m", "szkielet")
    return directory

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
