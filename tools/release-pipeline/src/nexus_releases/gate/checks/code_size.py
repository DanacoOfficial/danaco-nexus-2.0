# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/code_size.py
# Responsibility:   Implements code_size.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Układ i rozmiar kodu”: układ i rozmiar kodu, rozmiar PR oraz granice warstw (załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”)."""

from __future__ import annotations

import os
from pathlib import Path

from ...repository.check import check_layout
from ...repository.size import check_file_sizes, check_pull_request_size, merge_base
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


def _changed_in_pull_request(context: Context) -> set[str] | None:
    """Pliki dodane lub zmienione w PR; `None`, gdy bazy nie ma w klonie."""
    base_commit = merge_base(context.directory, _base())
    if base_commit is None:
        return None
    result = run_command(
        ["git", "diff", "--relative", "--name-only", "--diff-filter=AMR", base_commit, "HEAD"],
        context.directory,
        limit_s=60,
    )
    return set(result.output.split()) if result.ok else None


@check(32, "Układ i rozmiar kodu")
def code_size(context: Context) -> Outcome:
    tracked = [context.relative(path) for path in context.tracked()]
    # W PR rozmiar plików sprawdzany jest dla plików tego PR; całość sprawdza zdarzenie push.
    changed = _changed_in_pull_request(context) if context.event == "pr" else None
    measured = tracked if changed is None else [name for name in tracked if name in changed]
    notes = check_layout(tracked) + check_file_sizes(context.directory, measured)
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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
