"""Układ katalogów rejestru: wersje, kanały i blokady składnika albo ekosystemu."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .bledy import BladUzycia, BrakWersji

KANALY_SKLADNIKA = ("przedsionek", "wewnetrzna")
KANALY_EKOSYSTEMU = ("test", "produkcja")
_WERSJA = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{7,8}")
_IDENTYFIKATOR = re.compile(r"[a-z][a-z0-9-]*")


def poprawna_wersja(nazwa: str) -> bool:
    """Wersja ma postać RRRRMMDD-GGMMSS-skrót commita (7 albo 8 znaków)."""
    return _WERSJA.fullmatch(nazwa) is not None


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
        return self.kanaly / f"{nazwa}-poprzednie"

    def sciezka_blokady(self, nazwa: str) -> Path:
        self.sprawdz_kanal(nazwa)
        return self.blokada_wspolna or self.blokady / f"{nazwa}.blokada"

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
    """Kanały `przedsionek` i `wewnetrzna` składnika dzielą jedną blokadę."""
    if not _IDENTYFIKATOR.fullmatch(identyfikator):
        raise BladUzycia(f"Niepoprawny identyfikator składnika: {identyfikator!r}.")
    korzen = rejestr / "skladniki" / identyfikator
    return Magazyn(
        wersje=korzen / "wersje",
        kanaly=korzen / "kanaly",
        blokady=blokady,
        kanaly_dozwolone=KANALY_SKLADNIKA,
        blokada_wspolna=blokady / "przedsionek" / f"{identyfikator}.blokada",
    )


def magazyn_ekosystemu(rejestr: Path, blokady: Path) -> Magazyn:
    """Każdy kanał ekosystemu ma własną blokadę `<kanał>.blokada`."""
    korzen = rejestr / "ekosystem"
    return Magazyn(
        wersje=korzen / "wersje",
        kanaly=korzen / "kanaly",
        blokady=blokady,
        kanaly_dozwolone=KANALY_EKOSYSTEMU,
    )
