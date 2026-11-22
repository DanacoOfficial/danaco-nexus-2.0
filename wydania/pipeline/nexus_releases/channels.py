# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Przestawianie kanałów rejestru i cofnięcie do jednej z pięciu poprzednich wersji."""

from __future__ import annotations

from .errors import BladUzycia, BrakWersji
from .lock import Blokada, pod_blokada
from .storage import Magazyn
from .symlinks import (
    LIMIT_POPRZEDNICH,
    bez_powtorzen,
    nazwa_wersji,
    poprzednie,
    przestaw,
    zapisz_poprzednie,
)


def biezaca_wersja(magazyn: Magazyn, kanal: str) -> str | None:
    return nazwa_wersji(magazyn.kanal(kanal))


def poprzednie_wersje(magazyn: Magazyn, kanal: str) -> list[str]:
    return poprzednie(magazyn.katalog_poprzednich(kanal))


def przestaw_kanal(
    magazyn: Magazyn,
    kanal: str,
    wersja: str,
    *,
    blokada: Blokada | None = None,
    czekaj_s: float | None = None,
) -> str | None:
    """Ustawia kanał na wersję, dotychczasową odkłada na listę poprzednich; zwraca ją."""
    cel = magazyn.sprawdz_wersje(wersja)
    with pod_blokada(magazyn.sciezka_blokady(kanal), czekaj_s, blokada):
        dotychczasowa = biezaca_wersja(magazyn, kanal)
        if dotychczasowa == wersja:
            return dotychczasowa
        historia = bez_powtorzen([dotychczasowa, *poprzednie_wersje(magazyn, kanal)])
        historia = [stara for stara in historia if stara != wersja]
        # Najpierw lista, potem kanał: przerwanie w połowie zostawia najwyżej wersję wpisaną
        # dwa razy, a nie bieżącą, której historia nie zna.
        zapisz_poprzednie(magazyn.katalog_poprzednich(kanal), magazyn.wersje, historia)
        przestaw(magazyn.kanal(kanal), cel)
        return dotychczasowa


def cofnij(
    magazyn: Magazyn,
    kanal: str,
    numer: int = 1,
    *,
    blokada: Blokada | None = None,
    czekaj_s: float | None = None,
) -> tuple[str | None, str]:
    """Kieruje kanał na `<kanał>-previous/<numer>`; zwraca (wycofana, nowa bieżąca).

    Wycofana wersja nie wraca na listę, a nowsze od celu z niej wypadają, więc kolejne
    cofnięcie idzie dalej wstecz, a nie do wersji zepsutej.
    """
    if not 1 <= numer <= LIMIT_POPRZEDNICH:
        raise BladUzycia(f"Numer poprzedniej wersji to 1-{LIMIT_POPRZEDNICH}, nie {numer}.")
    with pod_blokada(magazyn.sciezka_blokady(kanal), czekaj_s, blokada):
        katalog = magazyn.katalog_poprzednich(kanal)
        cel = nazwa_wersji(katalog / str(numer))
        if cel is None:
            raise BrakWersji(f"Nie ma poprzedniej wersji nr {numer}.")
        sciezka_celu = magazyn.sprawdz_wersje(cel)
        wycofana = biezaca_wersja(magazyn, kanal)
        # Najpierw kanał, potem lista: przerwanie w połowie nie zostawia celu bez wskazania.
        przestaw(magazyn.kanal(kanal), sciezka_celu)
        reszta = [
            wersja
            for wersja in bez_powtorzen(poprzednie(katalog, od=numer + 1))
            if wersja not in (cel, wycofana)
        ]
        zapisz_poprzednie(katalog, magazyn.wersje, reszta)
        return wycofana, cel
