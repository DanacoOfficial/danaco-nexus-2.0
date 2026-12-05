# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/cleanup.py
# Responsibility:   Implements cleanup.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Sprzątanie”: po przebiegu nie zostają procesy ani katalogi tymczasowe kontroli jakości."""

from __future__ import annotations

import shutil
from pathlib import Path

from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import terminate_processes
from ..temporary import temporary_in_repository


def _remove(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
    else:
        path.unlink(missing_ok=True)


@check(27, "Sprzątanie")
def cleanup(context: Context) -> Outcome:
    """Kończy procesy w tle, usuwa katalogi tymczasowe przebiegu i sprawdza, że ich nie ma."""
    processes = terminate_processes()
    targets = list(context.work_dir.iterdir())
    targets += [
        context.directory / name
        for name in temporary_in_repository(context.directory) - context.temporary_before
    ]
    for target in targets:
        _remove(target)
    notes = [f"nie udało się usunąć: {target.name}" for target in targets if target.exists()]
    return Outcome.from_notes(
        "kontrola-jakosci", notes, processes=processes, removed=len(targets) - len(notes)
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
