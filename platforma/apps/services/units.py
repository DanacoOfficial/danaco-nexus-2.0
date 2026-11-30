# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostki systemd z szablonów `*.template` i wartości serwera.

Składnia szablonu:
  @NAZWA@    wartość z pliku; pusta to błąd, bo systemd czyta `User=` czy `ReadWritePaths=`
             bez wartości jako wyzerowanie ustawienia,
  @?NAZWA@   na początku wiersza: wiersz zostaje tylko wtedy, gdy NAZWA ma wartość.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Mapping
from pathlib import Path

from .errors import BladSzablonu
from .files import czytaj, roznica, zapisz_atomowo
from .values import NAZWA

SZABLONY = Path(__file__).resolve().parent / "templates"
ROZSZERZENIE = ".template"
_ZNACZNIK = re.compile(rf"@(\??)({NAZWA})@")
_WARUNEK = re.compile(rf"@\?({NAZWA})@")
_POZOSTALOSC = re.compile(r"@\??[A-Za-z_][A-Za-z0-9_]*@")
# Pusta wartość wyłącza wiersz warunkowy; „nie” włączyłoby go wbrew intencji.
_FALSZ = frozenset({"nie", "no", "false", "off", "0"})


def _wartosc(wartosci: Mapping[str, str], zmienna: str, miejsce: str) -> str:
    if zmienna not in wartosci:
        raise BladSzablonu(f"{miejsce}: brak {zmienna} w pliku wartości")
    return wartosci[zmienna]


def _podstaw(wiersz: str, wartosci: Mapping[str, str], miejsce: str) -> str:
    def zamien(dopasowanie: re.Match[str]) -> str:
        warunkowa, zmienna = dopasowanie.groups()
        if warunkowa:
            raise BladSzablonu(f"{miejsce}: @?{zmienna}@ działa tylko na początku wiersza")
        wartosc = _wartosc(wartosci, zmienna, miejsce)
        if not wartosc:
            raise BladSzablonu(
                f"{miejsce}: {zmienna} jest pusta, a wpis bez wartości zeruje ustawienie"
            )
        return wartosc

    return _ZNACZNIK.sub(zamien, wiersz)


def _wiersz_warunkowy(wiersz: str, wartosci: Mapping[str, str], miejsce: str) -> str | None:
    """Treść wiersza po znaczniku warunku albo None, gdy warunek wyłącza wiersz."""
    warunek = _WARUNEK.match(wiersz)
    if not warunek:
        return wiersz
    flaga = _wartosc(wartosci, warunek.group(1), miejsce)
    if flaga.lower() in _FALSZ:
        raise BladSzablonu(
            f"{miejsce}: {warunek.group(1)}={flaga} włącza wiersz; wyłącza go pusta wartość"
        )
    return wiersz[warunek.end() :] if flaga else None


def renderuj(szablon: str, wartosci: Mapping[str, str], nazwa: str = "szablon") -> str:
    wynik = []
    for numer, wiersz in enumerate(szablon.splitlines(keepends=True), start=1):
        miejsce = f"{nazwa}:{numer}"
        tresc = _wiersz_warunkowy(wiersz, wartosci, miejsce)
        if tresc is not None:
            wynik.append(_podstaw(tresc, wartosci, miejsce))
    tekst = "".join(wynik)
    pozostalosc = _POZOSTALOSC.search(tekst)
    if pozostalosc:
        raise BladSzablonu(f"{nazwa}: nierozpoznany symbol {pozostalosc.group(0)}")
    return tekst


def naglowek(szablon: str, plik_wartosci: str) -> str:
    return (
        f"# Wygenerowano z szablonu apps/services/templates/{szablon} i wartości {plik_wartosci}\n"
        "# (apps/services/render.py). Nie edytuj tutaj — zmień szablon i wyrenderuj ponownie.\n"
    )


def _sciezka_szablonu(plik: Path) -> str:
    """Ścieżka względem katalogu szablonów platformy (z podkatalogiem); obcy katalog daje samą nazwę."""
    try:
        return plik.resolve().relative_to(SZABLONY.resolve()).as_posix()
    except ValueError:
        return plik.name


def renderuj_katalog(
    szablony: Path, wartosci: Mapping[str, str], plik_wartosci: str | None
) -> dict[str, str]:
    """Zwraca {nazwa jednostki: treść}; bez nagłówka, gdy ``plik_wartosci`` to None."""
    pliki = sorted(szablony.glob(f"*{ROZSZERZENIE}"))
    if not pliki:
        raise BladSzablonu(f"brak szablonów *{ROZSZERZENIE} w {szablony}")
    jednostki = {}
    for plik in pliki:
        tekst = renderuj(czytaj(plik), wartosci, plik.name)
        if plik_wartosci is not None:
            tekst = naglowek(_sciezka_szablonu(plik), plik_wartosci) + tekst
        jednostki[plik.name.removesuffix(ROZSZERZENIE)] = tekst
    return jednostki


def zapisz(cel: Path, jednostki: Mapping[str, str]) -> None:
    for nazwa, tekst in jednostki.items():
        zapisz_atomowo(cel / nazwa, tekst, 0o644)
        print(f"ZAPISANO {cel / nazwa}")


def porownaj(cel: Path, jednostki: Mapping[str, str]) -> int:
    """Wypisuje stan każdej jednostki względem katalogu ``cel``; zwraca liczbę różnic."""
    roznice = 0
    for nazwa, tekst in jednostki.items():
        plik = cel / nazwa
        if not plik.is_file():
            print(f"BRAK     {nazwa}")
            roznice += 1
            continue
        obecny = czytaj(plik)
        if obecny == tekst:
            print(f"OK       {nazwa}")
            continue
        print(f"RÓŻNICA  {nazwa}")
        sys.stdout.writelines(roznica(obecny, tekst, str(plik), f"szablon {nazwa}"))
        roznice += 1
    return roznice
