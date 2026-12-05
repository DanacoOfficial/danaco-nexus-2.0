# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/scripts.py
# Responsibility:   Implements scripts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Skrypty powłoki”: shellcheck na każdym śledzonym skrypcie powłoki."""

from __future__ import annotations

import re
from pathlib import Path

from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command, tool_version

SHELL_SHEBANG = re.compile(rb"^#!\s*(?:/\S+/)?(?:env\s+(?:-S\s+)?)?(?:ba|da|k|z)?sh\b")
BATCH_SIZE = 200
DIAGNOSTIC = re.compile(r": (?:error|warning|note): ")


def _is_script(file: Path) -> bool:
    if file.suffix == ".sh":
        return True
    if file.suffix or not file.is_file():
        return False
    with file.open("rb") as stream:
        return SHELL_SHEBANG.match(stream.readline(200)) is not None


def shell_scripts(context: Context) -> list[Path]:
    """Funkcja zwraca pliki `*.sh` i śledzone pliki bez rozszerzenia z linią `#!` wskazującą
    powłokę."""
    return [file for file in context.tracked() if _is_script(file)]


@check(14, "Skrypty powłoki")
def shellcheck(context: Context) -> Outcome:
    scripts = shell_scripts(context)
    version = tool_version("shellcheck", context.directory)
    notes: list[str] = []
    diagnostics = 0
    for start in range(0, len(scripts), BATCH_SIZE):
        names = [context.relative(file) for file in scripts[start : start + BATCH_SIZE]]
        result = run_command(["shellcheck", "-x", "-f", "gcc", *names], context.directory)
        if result.ok:
            continue
        lines = [line for line in result.output.splitlines() if line.strip()]
        diagnostics += sum(1 for line in lines if DIAGNOSTIC.search(line))
        notes.extend(lines[:50])
    return Outcome.from_notes(
        "shellcheck", notes, version, scripts=len(scripts), diagnostics=diagnostics
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
