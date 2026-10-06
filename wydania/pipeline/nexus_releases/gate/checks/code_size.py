"""Kontrola 32: układ i rozmiar kodu, rozmiar PR oraz granice warstw (zał. A.13)."""

from __future__ import annotations

import os
from pathlib import Path

from ...repository.check import check_layout
from ...repository.size import check_file_sizes, check_pull_request_size
from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command, tool_version

DEFAULT_BASE = "origin/main"
BASE_VARIABLE = "GITHUB_BASE_REF"
IMPORT_LINTER_FILE = ".importlinter"
PYTHON_ROOTS = ("apps/*", "apps/*/src", "packages/*/src", "packages/*")


def _base() -> str:
    reference = os.environ.get(BASE_VARIABLE)
    return f"origin/{reference}" if reference else DEFAULT_BASE


def _has_import_contracts(directory: Path) -> bool:
    if (directory / IMPORT_LINTER_FILE).is_file():
        return True
    pyproject = directory / "pyproject.toml"
    return pyproject.is_file() and "[tool.importlinter]" in pyproject.read_text(encoding="utf-8")


def _import_path(directory: Path) -> str:
    paths = [directory, *(path for pattern in PYTHON_ROOTS for path in directory.glob(pattern))]
    return os.pathsep.join(str(path) for path in paths if path.is_dir())


def _layer_notes(context: Context) -> tuple[list[str], str]:
    if not _has_import_contracts(context.directory):
        return [], ""
    result = run_command(
        ["lint-imports"],
        context.directory,
        env={"PYTHONPATH": _import_path(context.directory)},
    )
    version = tool_version("lint-imports", context.directory)
    notes = [] if result.ok else [f"granice warstw (lint-imports): {result.output.strip()[-400:]}"]
    return notes, version


@check(32, "Układ i rozmiar kodu")
def code_size(context: Context) -> Outcome:
    tracked = [context.relative(path) for path in context.tracked()]
    notes = check_layout(tracked) + check_file_sizes(context.directory, tracked)
    warnings: list[str] = []
    if context.event == "pr":
        pull_request = check_pull_request_size(context.directory, _base())
        (warnings if context.local else notes).extend(pull_request)
    layer_notes, version = _layer_notes(context)
    return Outcome.from_notes(
        "nexus-releases repository size",
        notes + layer_notes,
        version,
        warnings=warnings,
        files=len(tracked),
    )
