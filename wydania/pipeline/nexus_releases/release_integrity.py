# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kontrola cykliczna integralności: pliki każdej wersji wskazanej kanałem zgodne z manifestem.

Wersja powstaje w przyjęciu z manifestem sum SHA-256 każdego pliku i nie ma prawa zapisu.
Kontrola przelicza sumy wszystkich wersji, na które wskazuje którykolwiek kanał albo lista
poprzednich (`<kanał>-previous/1-5`), więc zmiana choćby jednego bajtu w wersji, do której da się
jeszcze cofnąć, daje wynik czerwony. Kontrola nic nie zapisuje; timer uruchamia ją co godzinę.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .errors import BladIntegralnosci
from .storage import Magazyn, magazyn_ekosystemu, magazyn_skladnika, poprawny_identyfikator
from .version import NAZWA_MANIFESTU, weryfikuj_manifest
from .versions import NAZWA_MANIFESTU_WYDANIA, wskazania_kanalow

POLE_SUMY_MANIFESTU = "files_manifest_sha256"
NAZWA_ZAMKA = "components.lock.json"
ZAKRES_EKOSYSTEMU = "ecosystem"


@dataclass(frozen=True)
class VersionCheck:
    """Wynik kontroli jednej wersji; `problem` jest pusty, gdy wersja jest zgodna."""

    scope: str
    version: str
    channels: tuple[str, ...]
    problem: str | None = None

    @property
    def ok(self) -> bool:
        return self.problem is None


def _suma_z_manifestu_wydania(sciezka_wersji: Path) -> str | None:
    plik = sciezka_wersji / NAZWA_MANIFESTU_WYDANIA
    if not plik.is_file():
        return None
    try:
        dane = json.loads(plik.read_text(encoding="utf-8"))
    except json.JSONDecodeError as blad:
        raise BladIntegralnosci(f"{plik}: manifest nie jest poprawnym JSON ({blad}).") from blad
    suma = dane.get(POLE_SUMY_MANIFESTU)
    return suma if isinstance(suma, str) and suma else None


def _problem_wersji_skladnika(sciezka: Path) -> str | None:
    pliki = sciezka / "files"
    manifest = sciezka / NAZWA_MANIFESTU
    if not sciezka.is_dir():
        return "wersji wskazanej przez kanał nie ma w rejestrze"
    if not manifest.is_file():
        return f"brak {NAZWA_MANIFESTU}"
    if not pliki.is_dir():
        return "brak katalogu files"
    try:
        weryfikuj_manifest(pliki, manifest, _suma_z_manifestu_wydania(sciezka))
    except (BladIntegralnosci, OSError) as blad:
        return str(blad)
    return None


def _problem_wersji_ekosystemu(sciezka: Path) -> str | None:
    if not sciezka.is_dir():
        return "wersji wskazanej przez kanał nie ma w rejestrze"
    zamek = sciezka / NAZWA_ZAMKA
    if not zamek.is_file():
        return f"brak {NAZWA_ZAMKA}"
    try:
        dane = json.loads(zamek.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as blad:
        return f"{NAZWA_ZAMKA} nie do odczytu ({blad})"
    if not isinstance(dane, dict) or not isinstance(dane.get("components"), dict):
        return f"{NAZWA_ZAMKA} bez sekcji components"
    return None


def check_store(magazyn: Magazyn, scope: str) -> list[VersionCheck]:
    """Sprawdza każdą wersję wskazaną przez kanał magazynu; wynik w kolejności wersji."""
    sprawdz = (
        _problem_wersji_ekosystemu if scope == ZAKRES_EKOSYSTEMU else _problem_wersji_skladnika
    )
    return [
        VersionCheck(scope, wersja, tuple(kanaly), sprawdz(magazyn.wersje / wersja))
        for wersja, kanaly in sorted(wskazania_kanalow(magazyn).items())
    ]


def _identyfikatory_skladnikow(rejestr: Path) -> list[str]:
    korzen = rejestr / "apps"
    if not korzen.is_dir():
        return []
    return sorted(
        wpis.name
        for wpis in korzen.iterdir()
        if wpis.is_dir() and poprawny_identyfikator(wpis.name)
    )


def check_registry(rejestr: Path, blokady: Path) -> list[VersionCheck]:
    """Kontrola wszystkich składników i ekosystemu: każda wersja wskazana kanałem."""
    wyniki: list[VersionCheck] = []
    for identyfikator in _identyfikatory_skladnikow(rejestr):
        magazyn = magazyn_skladnika(rejestr, identyfikator, blokady)
        wyniki += check_store(magazyn, f"apps/{identyfikator}")
    wyniki += check_store(magazyn_ekosystemu(rejestr, blokady), ZAKRES_EKOSYSTEMU)
    return wyniki
