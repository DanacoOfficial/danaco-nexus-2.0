# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/template_files.py
# Responsibility:   Implements template_files.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Pliki szablonu”: pliki zarządzane szkieletem repozytorium, układ katalogów i deklaracja składnika."""

from __future__ import annotations

import tempfile
from pathlib import Path

from ...errors import UsageError
from ...repository.check import check_repository
from ...repository.registry import load_registry
from ...repository.size import merge_base
from ...repository.template import DEFAULT_TEMPLATE, MANAGED_FILES
from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command
from .code_size import _base


def _notes(context: Context, directory: Path) -> list[str]:
    return check_repository(
        directory, load_registry(with_trial=True), context.tool_versions, DEFAULT_TEMPLATE
    )


def _base_notes(context: Context) -> set[str] | None:
    """Uwagi szablonu na gałęzi bazowej PR; `None`, gdy bazy nie ma w klonie."""
    base_commit = merge_base(context.directory, _base())
    if base_commit is None:
        return None
    with tempfile.TemporaryDirectory(prefix="szablon-baza-") as temporary:
        tree = Path(temporary) / "baza"
        added = run_command(
            ["git", "worktree", "add", "-q", "--detach", str(tree), base_commit],
            context.directory,
            limit_s=120,
        )
        if not added.ok:
            return None
        prefix = run_command(["git", "rev-parse", "--show-prefix"], context.directory, limit_s=30)
        try:
            return set(_notes(context, tree / prefix.output.strip()))
        except UsageError:
            return set()
        finally:
            run_command(
                ["git", "worktree", "remove", "--force", str(tree)], context.directory, limit_s=60
            )


@check(2, "Pliki szablonu")
def template_files(context: Context) -> Outcome:
    notes = _notes(context, context.directory)
    # W PR liczą się uwagi wprowadzone przez PR; braki istniejące już na gałęzi bazowej sprawdza push.
    base_notes = _base_notes(context) if context.event == "pr" and notes else None
    if base_notes is not None:
        notes = [note for note in notes if note not in base_notes]
    return Outcome.from_notes(
        "nexus-releases repository check", notes, managed_files=len(MANAGED_FILES)
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
