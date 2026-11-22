# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wywołanie nakładki `danaco-nexus-releases-seal` (utwardzenie wersji jako root przez `sudo -n`)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .errors import BladWydania
from .gate.run import run_command

SEAL_COMMAND = "/usr/local/sbin/danaco-nexus-releases-seal"
SEAL_TIMEOUT_S = 1800

#: (składnik albo `None` dla ekosystemu, wersja)
Sealer = Callable[[str | None, str], None]
Preparer = Callable[[str], None]


def _run(arguments: list[str], action: str) -> None:
    result = run_command(
        ["sudo", "-n", SEAL_COMMAND, *arguments], Path("/"), limit_s=SEAL_TIMEOUT_S
    )
    if not result.ok:
        raise BladWydania(f"{action} (kod {result.code}): {result.output.strip()[-300:]}")


def sudo_sealer(component: str | None, version: str) -> None:
    _run(["--ecosystem", version] if component is None else [component, version], "Utwardzenie")


def sudo_preparer(component: str) -> None:
    """Zakłada katalogi składnika w rejestrze (pierwsze przyjęcie składnika)."""
    _run(["--prepare", component], "Założenie katalogów składnika")
