# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Układ katalogów rejestru: wersje, kanały i blokady składnika albo ekosystemu."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .errors import BladUzycia, BrakWersji

KANALY_SKLADNIKA = ("staging", "internal")
KANALY_EKOSYSTEMU = ("test", "production")
_WERSJA = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{7,8}")
_IDENTYFIKATOR = re.compile(r"[a-z][a-z0-9-]*")


def poprawna_wersja(nazwa: str) -> bool:
    """Wersja ma postać RRRRMMDD-GGMMSS-skrót commita (7 albo 8 znaków)."""
    return _WERSJA.fullmatch(nazwa) is not None


def poprawny_identyfikator(nazwa: str) -> bool:
    return _IDENTYFIKATOR.fullmatch(nazwa) is not None


@dataclass(frozen=True)
class Magazyn:
    """Miejsce wersji i kanałów jednego składnika albo ekosystemu."""

    wersje: Path
    kanaly: Path
    blokady: Path
    kanaly_dozwolone: tuple[str, ...]
    blokada_wspolna: Path | None = None

    def kanal(self, nazwa: str) -> Path:
        self.sprawdz_kanal(nazwa)
        return self.kanaly / nazwa

    def katalog_poprzednich(self, nazwa: str) -> Path:
        self.sprawdz_kanal(nazwa)
        return self.kanaly / f"{nazwa}-previous"

    def sciezka_blokady(self, nazwa: str) -> Path:
        self.sprawdz_kanal(nazwa)
        return self.blokada_wspolna or self.blokady / f"{nazwa}.lock"

    def sprawdz_kanal(self, nazwa: str) -> None:
        if nazwa not in self.kanaly_dozwolone:
            dozwolone = ", ".join(self.kanaly_dozwolone)
            raise BladUzycia(f"Nieznany kanał {nazwa!r}; dozwolone: {dozwolone}.")

    def sprawdz_wersje(self, wersja: str) -> Path:
        """Ścieżka istniejącej wersji; odrzuca nazwy spoza formatu (np. z `..`)."""
        if not poprawna_wersja(wersja):
            raise BladUzycia(f"Niepoprawna nazwa wersji: {wersja!r}.")
        sciezka = self.wersje / wersja
        if not sciezka.is_dir():
            raise BrakWersji(f"Nie ma wersji {wersja} w {self.wersje}.")
        return sciezka


def magazyn_skladnika(rejestr: Path, identyfikator: str, blokady: Path) -> Magazyn:
    """Kanały `staging` i `internal` składnika dzielą jedną blokadę (`releases/apps/<id>/`)."""
    if not poprawny_identyfikator(identyfikator):
        raise BladUzycia(f"Niepoprawny identyfikator składnika: {identyfikator!r}.")
    korzen = rejestr / "apps" / identyfikator
    return Magazyn(
        wersje=korzen / "versions",
        kanaly=korzen / "channels",
        blokady=blokady,
        kanaly_dozwolone=KANALY_SKLADNIKA,
        blokada_wspolna=blokady / "staging" / f"{identyfikator}.lock",
    )


def magazyn_ekosystemu(rejestr: Path, blokady: Path) -> Magazyn:
    """Wersje w `wydania/ecosystem/`, kanały w `wydania/ecosystem/channels/`; każdy kanał ma blokadę `<kanał>.lock`."""
    return Magazyn(
        wersje=rejestr / "ecosystem",
        kanaly=rejestr / "ecosystem" / "channels",
        blokady=blokady,
        kanaly_dozwolone=KANALY_EKOSYSTEMU,
    )
