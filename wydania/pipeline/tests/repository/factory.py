"""Pomocnik testów: repozytorium git ze szkieletu bez blokad (bez uruchamiania uv i pnpm)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from nexus_releases.gate.config import DEFAULT_TOOL_VERSIONS, load_tool_versions
from nexus_releases.repository.registry import RepositoryEntry, load_registry
from nexus_releases.repository.template import DEFAULT_TEMPLATE, render, variables

PLATFORM_SHA = "c" * 40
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
        env={"PATH": "/usr/bin:/bin:/danaco/programy/bin", "HOME": str(directory), **IDENTITY},
    )


def skeleton_repository(
    directory: Path, entry: RepositoryEntry | None = None, sha: str = PLATFORM_SHA
) -> Path:
    """Repozytorium git z plikami szkieletu zatwierdzonymi jednym commitem."""
    entry = entry or load_registry()["identity"]
    values = variables(entry, load_tool_versions(DEFAULT_TOOL_VERSIONS), sha)
    for name, text in render(DEFAULT_TEMPLATE, values).items():
        (directory / name).parent.mkdir(parents=True, exist_ok=True)
        (directory / name).write_text(text, encoding="utf-8")
    git(directory, "init", "-q", "-b", "main")
    git(directory, "add", "-A")
    git(directory, "commit", "-q", "-m", "szkielet")
    return directory
