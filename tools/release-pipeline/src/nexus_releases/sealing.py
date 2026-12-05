# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/sealing.py
# Responsibility:   Implements sealing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wywołanie programu utwardzającego wersje (jako root przez `sudo -n`).

Ścieżkę programu podaje zmienna `DANACO_NEXUS_2_RELEASES_SEAL_COMMAND`.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .environment import SEAL_COMMAND_VARIABLE, required_path
from .errors import ReleaseError
from .gate.run import run_command

SEAL_TIMEOUT_S = 1800

#: Funkcja przyjmuje składnik albo `None` dla ekosystemu oraz wersję.
Sealer = Callable[[str | None, str], None]
Preparer = Callable[[str], None]


def _run(arguments: list[str], action: str) -> None:
    command = required_path(None, SEAL_COMMAND_VARIABLE, "program utwardzający wersje")
    result = run_command(
        ["sudo", "-n", str(command), *arguments], Path("/"), limit_s=SEAL_TIMEOUT_S
    )
    if not result.ok:
        raise ReleaseError(f"{action} (kod {result.code}): {result.output.strip()[-300:]}")


def sudo_sealer(component: str | None, version: str) -> None:
    _run(["--ecosystem", version] if component is None else [component, version], "Utwardzenie")


def sudo_preparer(component: str) -> None:
    """Zakłada katalogi składnika w rejestrze (pierwsze przyjęcie składnika)."""
    _run(["--prepare", component], "Założenie katalogów składnika")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
