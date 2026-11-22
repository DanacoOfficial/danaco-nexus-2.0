# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Plik blokady programów usług: przypięte wersje, adresy HTTPS i sumy SHA-256."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import BladBlokady

PLIK_BLOKADY = Path(__file__).resolve().parent / "programs.lock.json"
KORZEN_PROGRAMOW = Path("/danaco-nexus/danaco-services")
#: Programy instalowane poza KORZEN_PROGRAMOW/<nazwa>: Stalwart leży w katalogu programu poczty serwera.
KATALOGI_WLASNE = {"stalwart": Path("/danaco-nexus/danaco-mail/server/app")}
FORMATY = ("tar.gz", "tar.bz2", "tar.xz", "zip", "plik")
SCHEMAT = 1
_SHA256 = re.compile(r"[0-9a-f]{64}")
_NAZWA = re.compile(r"[a-z][a-z0-9-]*")
_WERSJA = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+_-]*")
_NAZWA_PLIKU = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_POLA = {
    "nazwa", "wersja", "adres", "sha256", "rozmiar", "format", "pomin_poziomy", "katalog",
    "zrodlo_sumy", "nazwa_pliku",
}  # fmt: skip


@dataclass(frozen=True)
class Program:
    nazwa: str
    wersja: str
    adres: str
    sha256: str
    rozmiar: int
    format: str
    pomin_poziomy: int
    katalog: Path
    zrodlo_sumy: str
    nazwa_pliku: str | None


def _wpis_programu(surowy: Any, korzen: Path) -> Program:
    if not isinstance(surowy, dict):
        raise BladBlokady("wpis programu nie jest obiektem")
    nazwa = surowy.get("nazwa", "?")
    miejsce = f"program {nazwa}"
    nieznane = set(surowy) - _POLA
    if nieznane:
        raise BladBlokady(f"{miejsce}: nieznane pola {sorted(nieznane)}")
    for pole in ("nazwa", "wersja", "adres", "sha256", "format", "katalog", "zrodlo_sumy"):
        if not isinstance(surowy.get(pole), str):
            raise BladBlokady(f"{miejsce}: brak pola {pole}")
    _sprawdz_pola_tekstowe(surowy, miejsce)
    rozmiar, poziomy = surowy.get("rozmiar"), surowy.get("pomin_poziomy")
    if not isinstance(rozmiar, int) or isinstance(rozmiar, bool) or rozmiar <= 0:
        raise BladBlokady(f"{miejsce}: rozmiar musi być dodatnią liczbą całkowitą")
    if not isinstance(poziomy, int) or isinstance(poziomy, bool) or not 0 <= poziomy <= 1:
        raise BladBlokady(f"{miejsce}: pomin_poziomy musi być 0 albo 1")
    katalog = katalog_programu(surowy["nazwa"], surowy["wersja"], korzen)
    if Path(surowy["katalog"]) != katalog_programu(surowy["nazwa"], surowy["wersja"]):
        raise BladBlokady(
            f"{miejsce}: katalog musi być /danaco-nexus/danaco-services/<nazwa>/<wersja>"
        )
    return Program(
        nazwa=surowy["nazwa"], wersja=surowy["wersja"], adres=surowy["adres"],
        sha256=surowy["sha256"], rozmiar=rozmiar, format=surowy["format"],
        pomin_poziomy=poziomy, katalog=katalog, zrodlo_sumy=surowy["zrodlo_sumy"],
        nazwa_pliku=surowy.get("nazwa_pliku"),
    )  # fmt: skip


def katalog_programu(nazwa: str, wersja: str, korzen: Path = KORZEN_PROGRAMOW) -> Path:
    """Katalog wersji programu; inny `korzen` (testy, inne układy) zawsze daje <korzen>/<nazwa>/<wersja>."""
    if korzen == KORZEN_PROGRAMOW and nazwa in KATALOGI_WLASNE:
        return KATALOGI_WLASNE[nazwa] / wersja
    return korzen / nazwa / wersja


def _sprawdz_pola_tekstowe(surowy: dict[str, Any], miejsce: str) -> None:
    if not _NAZWA.fullmatch(surowy["nazwa"]):
        raise BladBlokady(f"{miejsce}: nazwa spoza [a-z0-9-]")
    if not _WERSJA.fullmatch(surowy["wersja"]):
        raise BladBlokady(f"{miejsce}: niepoprawna wersja")
    if not surowy["adres"].startswith("https://") or " " in surowy["adres"]:
        raise BladBlokady(f"{miejsce}: adres musi być adresem HTTPS")
    if not _SHA256.fullmatch(surowy["sha256"]):
        raise BladBlokady(f"{miejsce}: sha256 musi mieć 64 znaki szesnastkowe (małe litery)")
    if surowy["format"] not in FORMATY:
        raise BladBlokady(f"{miejsce}: format spoza {FORMATY}")
    nazwa_pliku = surowy.get("nazwa_pliku")
    if (surowy["format"] == "plik") != (nazwa_pliku is not None):
        raise BladBlokady(f"{miejsce}: nazwa_pliku wymagana dokładnie dla formatu plik")
    if nazwa_pliku is not None and not _NAZWA_PLIKU.fullmatch(nazwa_pliku):
        raise BladBlokady(f"{miejsce}: niepoprawna nazwa_pliku")


def wczytaj_blokade(
    sciezka: Path = PLIK_BLOKADY, korzen: Path = KORZEN_PROGRAMOW
) -> dict[str, Program]:
    """Programy z pliku blokady wg nazwy; `korzen` zastępuje /danaco-nexus/danaco-services (testy, inne układy)."""
    try:
        dane = json.loads(sciezka.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as blad:
        raise BladBlokady(f"{sciezka.name}: nie można wczytać ({blad})") from blad
    if not isinstance(dane, dict) or dane.get("schemat") != SCHEMAT:
        raise BladBlokady(f"{sciezka.name}: oczekiwano obiektu ze schematem {SCHEMAT}")
    wpisy = dane.get("programy")
    if not isinstance(wpisy, list) or not wpisy:
        raise BladBlokady(f"{sciezka.name}: brak listy programów")
    programy: dict[str, Program] = {}
    for wpis in wpisy:
        program = _wpis_programu(wpis, korzen)
        if program.nazwa in programy:
            raise BladBlokady(f"program {program.nazwa} podany drugi raz")
        programy[program.nazwa] = program
    return programy
