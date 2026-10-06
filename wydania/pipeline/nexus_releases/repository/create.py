"""Zakładanie repozytorium ze szkieletu (`repository create`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..errors import BladUzycia
from ..gate.run import run_command
from .registry import RepositoryEntry
from .template import render, variables

GITHUB_OWNER = "DanacoGroup"
STEP_LIMIT_S = 300


def _step(command: list[str], directory: Path, what: str) -> None:
    result = run_command(command, directory, limit_s=STEP_LIMIT_S)
    if not result.ok:
        raise BladUzycia(f"{what} nie powiodło się: {result.output.strip()}")


def _write(directory: Path, files: dict[str, str]) -> None:
    if directory.exists() and any(directory.iterdir()):
        raise BladUzycia(f"Katalog {directory} nie jest pusty.")
    for name, text in files.items():
        target = directory / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def create_repository(
    entry: RepositoryEntry,
    directory: Path,
    *,
    tool_versions: dict[str, Any],
    template: Path,
    remote: bool,
) -> None:
    """Pliki szkieletu, blokady zależności, pierwszy commit na `main` i opcjonalnie GitHub."""
    files = render(template, variables(entry, tool_versions))
    _write(directory, files)
    _step(["git", "init", "-q", "-b", "main"], directory, "git init")
    _step(["uv", "lock"], directory, "uv lock")
    _step(["pnpm", "install", "--lockfile-only"], directory, "pnpm install --lockfile-only")
    _step(["git", "add", "-A"], directory, "git add")
    _step(
        ["git", "commit", "-q", "-m", "Szkielet repozytorium z szablonu"], directory, "git commit"
    )
    if remote:
        _step(
            [
                "gh",
                "repo",
                "create",
                f"{GITHUB_OWNER}/{entry.repository}",
                "--private",
                "--source",
                ".",
                "--remote",
                "origin",
                "--push",
            ],
            directory,
            "gh repo create",
        )
