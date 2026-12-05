# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/symlinks.py
# Responsibility:   Implements symlinks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Atomowa zmiana celu dowiązań i lista poprzednich wersji kanału."""

from __future__ import annotations

import os
import re
from collections.abc import Iterable
from pathlib import Path

PREVIOUS_LIMIT = 5
_NUMER = re.compile(r"[0-9]+")
_FILES_DIRECTORY = "files"


def repoint(link: Path, target: Path) -> None:
    """Kieruje dowiązanie na cel jednym rename(2), więc nigdy nie zostaje bez wartości."""
    temporary = link.with_name(f".{link.name}.new")
    # Pozostałość po przerwanym przebiegu: dowiązanie docelowe pozostało wtedy bez zmian.
    temporary.unlink(missing_ok=True)
    os.symlink(target, temporary)
    try:
        os.replace(temporary, link)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def version_name(link: Path) -> str | None:
    """Nazwa wersji, na którą wskazuje dowiązanie kanału albo środowiska; None bez dowiązania."""
    if not link.is_symlink():
        return None
    target = link.resolve()
    # Dowiązanie środowiska wskazuje na `wersje/<wersja>/files`, kanał na `wersje/<wersja>`.
    return target.parent.name if target.name == _FILES_DIRECTORY else target.name


def without_duplicates(wersje: Iterable[str | None]) -> list[str]:
    """Odsiewa puste wpisy i powtórzenia, zachowując kolejność pierwszych wystąpień."""
    seen: dict[str, None] = {}
    for version in wersje:
        if version:
            seen.setdefault(version)
    return list(seen)


def previous(directory: Path, od: int = 1, ile: int = PREVIOUS_LIMIT) -> list[str]:
    """Funkcja zwraca wersje z pozycji `od`…`ile` listy poprzednich w kolejności numerów."""
    names = (version_name(directory / str(nr)) for nr in range(od, ile + 1))
    return [name for name in names if name]


def save_previous(
    directory: Path, version_directory: Path, wersje: list[str], ile: int = PREVIOUS_LIMIT
) -> None:
    """Zapisuje pozycje 1, 2, … w kolejności argumentów (najwyżej `ile`); wyższe numery usuwa."""
    directory.mkdir(parents=True, exist_ok=True)
    saved = wersje[:ile]
    for numer, version in enumerate(saved, start=1):
        repoint(directory / str(numer), version_directory / version)
    for entry in directory.iterdir():
        if entry.is_symlink() and _NUMER.fullmatch(entry.name) and int(entry.name) > len(saved):
            entry.unlink()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
