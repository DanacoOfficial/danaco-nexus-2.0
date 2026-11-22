# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Lista wersji składnika z kanałami, w których stoją, i danymi z manifestu."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .errors import BladIntegralnosci
from .storage import Magazyn
from .symlinks import nazwa_wersji

KATALOG_KANALOW = "channels"
#: punkty cofnięcia produkcji leżą obok wersji (`releases/<element>/rollback`) i nie są wersją
KATALOG_COFNIEC = "rollback"

NAZWA_MANIFESTU_WYDANIA = "manifest.json"
_PODPIS_MANIFESTU = "manifest.json.bundle"


@dataclass(frozen=True)
class InformacjaOWersji:
    wersja: str
    kanaly: tuple[str, ...]
    commit: str | None
    pull_request: int | None
    przyjeto: str | None
    rollback_floor: str | None

    @property
    def do_cofniecia(self) -> bool:
        return any("-previous/" in kanal for kanal in self.kanaly)


def lista_wersji(katalog_wersji: Path) -> list[str]:
    """Wersje od najstarszej; pomija wpisy ukryte, katalogi `<wersja>.tmp` w trakcie przyjęcia
    katalog kanałów ekosystemu (`ecosystem/channels`) i punkty cofnięcia (`rollback`)."""
    if not katalog_wersji.is_dir():
        return []
    return sorted(
        wpis.name
        for wpis in katalog_wersji.iterdir()
        if wpis.is_dir()
        and not wpis.name.startswith(".")
        and not wpis.name.endswith(".tmp")
        and wpis.name not in (KATALOG_KANALOW, KATALOG_COFNIEC)
    )


def wskazania_kanalow(magazyn: Magazyn) -> dict[str, list[str]]:
    """Dla każdej wersji wskazanej przez kanał albo listę poprzednich: nazwy tych wskazań."""
    wskazania: dict[str, list[str]] = {}
    for kanal in magazyn.kanaly_dozwolone:
        biezaca = nazwa_wersji(magazyn.kanal(kanal))
        if biezaca:
            wskazania.setdefault(biezaca, []).append(kanal)
        katalog = magazyn.katalog_poprzednich(kanal)
        for numer in range(1, 6):
            poprzednia = nazwa_wersji(katalog / str(numer))
            if poprzednia:
                wskazania.setdefault(poprzednia, []).append(f"{kanal}-previous/{numer}")
    return wskazania


def _manifest(sciezka_wersji: Path) -> dict[str, Any]:
    plik = sciezka_wersji / NAZWA_MANIFESTU_WYDANIA
    if not plik.is_file():
        return {}
    try:
        return json.loads(plik.read_text(encoding="utf-8"))
    except json.JSONDecodeError as blad:
        raise BladIntegralnosci(f"{plik}: manifest nie jest poprawnym JSON ({blad}).") from blad


def _przyjeto(sciezka_wersji: Path) -> str | None:
    for nazwa in (_PODPIS_MANIFESTU, NAZWA_MANIFESTU_WYDANIA):
        plik = sciezka_wersji / nazwa
        if plik.is_file():
            czas = datetime.fromtimestamp(plik.stat().st_mtime, tz=UTC)
            return czas.strftime("%Y-%m-%dT%H:%M:%SZ")
    return None


def informacje_o_wersjach(magazyn: Magazyn) -> list[InformacjaOWersji]:
    """Wersje od najstarszej z kanałami i danymi manifestu; wersje bez manifestu mają pola puste."""
    wskazania = wskazania_kanalow(magazyn)
    wynik = []
    for wersja in lista_wersji(magazyn.wersje):
        sciezka = magazyn.wersje / wersja
        manifest = _manifest(sciezka)
        zrodlo = manifest.get("source") or {}
        wynik.append(
            InformacjaOWersji(
                wersja=wersja,
                kanaly=tuple(wskazania.get(wersja, ())),
                commit=manifest.get("commit"),
                pull_request=zrodlo.get("pull_request"),
                przyjeto=_przyjeto(sciezka),
                rollback_floor=manifest.get("rollback_floor"),
            )
        )
    return wynik
