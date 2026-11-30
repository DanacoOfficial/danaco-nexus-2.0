# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Atomowe przestawianie dowiązań i lista poprzednich wersji kanału."""

from __future__ import annotations

import os
import re
from collections.abc import Iterable
from pathlib import Path

LIMIT_POPRZEDNICH = 5
_NUMER = re.compile(r"[0-9]+")
_KATALOG_PLIKOW = "files"


def przestaw(dowiazanie: Path, cel: Path) -> None:
    """Kieruje dowiązanie na cel jednym rename(2), więc nigdy nie zostaje bez wartości."""
    tymczasowe = dowiazanie.with_name(f".{dowiazanie.name}.nowe")
    # Pozostałość po przerwanym przebiegu: dowiązanie docelowe pozostało wtedy bez zmian.
    tymczasowe.unlink(missing_ok=True)
    os.symlink(cel, tymczasowe)
    try:
        os.replace(tymczasowe, dowiazanie)
    except BaseException:
        tymczasowe.unlink(missing_ok=True)
        raise


def nazwa_wersji(dowiazanie: Path) -> str | None:
    """Nazwa wersji, na którą wskazuje dowiązanie kanału albo środowiska; None bez dowiązania."""
    if not dowiazanie.is_symlink():
        return None
    cel = dowiazanie.resolve()
    # Dowiązanie środowiska wskazuje na `wersje/<wersja>/files`, kanał na `wersje/<wersja>`.
    return cel.parent.name if cel.name == _KATALOG_PLIKOW else cel.name


def bez_powtorzen(wersje: Iterable[str | None]) -> list[str]:
    """Odsiewa puste wpisy i powtórzenia, zachowując kolejność pierwszych wystąpień."""
    widziane: dict[str, None] = {}
    for wersja in wersje:
        if wersja:
            widziane.setdefault(wersja)
    return list(widziane)


def poprzednie(katalog: Path, od: int = 1, ile: int = LIMIT_POPRZEDNICH) -> list[str]:
    """Wersje z pozycji `od`…`ile` listy poprzednich w kolejności numerów."""
    nazwy = (nazwa_wersji(katalog / str(nr)) for nr in range(od, ile + 1))
    return [nazwa for nazwa in nazwy if nazwa]


def zapisz_poprzednie(
    katalog: Path, katalog_wersji: Path, wersje: list[str], ile: int = LIMIT_POPRZEDNICH
) -> None:
    """Zapisuje pozycje 1, 2, … w kolejności argumentów (najwyżej `ile`); wyższe numery usuwa."""
    katalog.mkdir(parents=True, exist_ok=True)
    zapisane = wersje[:ile]
    for numer, wersja in enumerate(zapisane, start=1):
        przestaw(katalog / str(numer), katalog_wersji / wersja)
    for wpis in katalog.iterdir():
        if wpis.is_symlink() and _NUMER.fullmatch(wpis.name) and int(wpis.name) > len(zapisane):
            wpis.unlink()
