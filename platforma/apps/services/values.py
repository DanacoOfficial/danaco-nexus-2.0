# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Plik wartości serwera: wiersze NAZWA=wartość czytane przez renderery i przez powłokę."""

from __future__ import annotations

import re
from pathlib import Path

from .errors import BladSzablonu

NAZWA = r"[A-Z][A-Z0-9_]*"
_WPIS = re.compile(rf"({NAZWA})=(.*)")
# Powłoka czyta ten sam plik (`set -a; . plik`), więc spacja, cudzysłów czy $ znaczyłyby co innego
# dla powłoki, systemd i renderera.
_WARTOSC = re.compile(r"[A-Za-z0-9_./:+,=-]*")


def wczytaj_wartosci(sciezka: Path) -> dict[str, str]:
    """Wartości z pliku; komentarze (`#`) i puste wiersze są pomijane."""
    wartosci: dict[str, str] = {}
    for numer, wiersz in enumerate(sciezka.read_text(encoding="utf-8").splitlines(), start=1):
        wiersz = wiersz.strip()
        if not wiersz or wiersz.startswith("#"):
            continue
        miejsce = f"{sciezka.name}:{numer}"
        dopasowanie = _WPIS.fullmatch(wiersz)
        if not dopasowanie:
            raise BladSzablonu(f"{miejsce}: oczekiwano NAZWA=wartość (nazwa wielkimi literami)")
        nazwa, wartosc = dopasowanie.groups()
        if not _WARTOSC.fullmatch(wartosc):
            raise BladSzablonu(f"{miejsce}: wartość {nazwa} ma znak spoza [A-Za-z0-9_./:+,=-]")
        if nazwa in wartosci:
            raise BladSzablonu(f"{miejsce}: {nazwa} podana drugi raz")
        wartosci[nazwa] = wartosc
    return wartosci


def wczytaj_wiele(sciezki: list[Path]) -> dict[str, str]:
    """Wartości z kilku plików; późniejszy plik nadpisuje wcześniejszy."""
    wartosci: dict[str, str] = {}
    for sciezka in sciezki:
        wartosci.update(wczytaj_wartosci(sciezka))
    return wartosci
