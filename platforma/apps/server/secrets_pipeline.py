# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Miejsca klucza podpisu wydań i tokenów potoku poza środowiskami składników.

Nazwy, właściciele i okresy rotacji pochodzą z `secrets_manifest.py` (architektura-platforma.md,
rozdział „Sekrety: miejsca i rotacja”, krok „Miejsca klucza podpisu i tokenów”). Wartości wystawia właściciel (`cosign generate-key-pair`, rejestr pakietów)
i zapisuje poleceniem `secrets zaloz`; ten moduł przygotowuje katalogi, zapisuje i kontroluje pliki.
"""

from __future__ import annotations

import os
import pwd
import stat
import time
from collections.abc import Iterator
from pathlib import Path

from . import secrets_check
from .secrets_check import Wynik
from .secrets_manifest import (
    KATALOGI_POTOKU,
    KLUCZ_PUBLICZNY_PODPISU,
    KORZEN_SEKRETOW,
    MIEJSCA_POTOKU,
    SEKRETY_POTOKU,
    SekretPotoku,
    korzen_sekretow,
)
from .secrets_write import BladSekretu, sprawdz_wartosc, zapisz_sekret

TRYB_KLUCZA_PUBLICZNEGO = 0o644


def grupa_potoku(nazwa: str) -> bool:
    return nazwa in MIEJSCA_POTOKU


def katalog_grupy(grupa: str, korzen: Path = KORZEN_SEKRETOW) -> Path:
    return korzen_sekretow(korzen) / MIEJSCA_POTOKU[grupa].katalog


def znajdz(grupa: str, nazwa: str) -> SekretPotoku:
    for sekret in SEKRETY_POTOKU:
        if sekret.grupa == grupa and sekret.nazwa == nazwa:
            return sekret
    raise BladSekretu(f"{grupa}/{nazwa}: nazwy nie ma w manifeście sekretów potoku")


def _konto(nazwa: str) -> pwd.struct_passwd:
    try:
        return pwd.getpwnam(nazwa)
    except KeyError as blad:
        raise BladSekretu(
            f"konto {nazwa} nie istnieje: najpierw `install accounts --wykonaj`"
        ) from blad


def _uid_konta(nazwa: str) -> int | None:
    try:
        return pwd.getpwnam(nazwa).pw_uid
    except KeyError:
        return None


def _ustaw_katalog(sciezka: Path, wlasciciel: str, tryb: int) -> bool:
    """Zakłada katalog albo poprawia jego prawa; zwraca True, gdy cokolwiek zmieniono."""
    konto = _konto(wlasciciel)
    zmiana = not sciezka.is_dir()
    if zmiana:
        sciezka.mkdir(mode=tryb)
    stan = sciezka.stat()
    if stat.S_IMODE(stan.st_mode) != tryb:
        os.chmod(sciezka, tryb)
        zmiana = True
    if (stan.st_uid, stan.st_gid) != (konto.pw_uid, konto.pw_gid):
        os.chown(sciezka, konto.pw_uid, konto.pw_gid)
        zmiana = True
    return zmiana


def przygotuj_katalogi(korzen: Path = KORZEN_SEKRETOW) -> list[Path]:
    """Zakłada katalogi miejsc sekretów z właścicielami i prawami; zwraca zmienione ścieżki."""
    korzen = korzen_sekretow(korzen)
    if os.geteuid() != 0:
        raise BladSekretu("przygotowanie katalogów potoku wymaga uprawnień root")
    if not korzen.is_dir():
        raise BladSekretu(f"brak katalogu {korzen}")
    return [
        korzen / k.sciezka
        for k in KATALOGI_POTOKU
        if _ustaw_katalog(korzen / k.sciezka, k.wlasciciel, k.tryb)
    ]


def _sciezka(korzen: Path, grupa: str, nazwa: str) -> Path:
    znajdz(grupa, nazwa)
    return katalog_grupy(grupa, korzen) / nazwa


def zaloz(korzen: Path, grupa: str, nazwa: str, wartosc: str) -> Path:
    """Zakłada nowy sekret potoku; istniejący plik wymaga `rotuj`."""
    sciezka = _sciezka(korzen, grupa, nazwa)
    if sciezka.exists():
        raise BladSekretu(f"{sciezka} już istnieje: użyj rotuj")
    zapisz_sekret(sciezka, sprawdz_wartosc(nazwa, wartosc), MIEJSCA_POTOKU[grupa].wlasciciel)
    return sciezka


def rotuj(korzen: Path, grupa: str, nazwa: str, wartosc: str) -> Path:
    sciezka = _sciezka(korzen, grupa, nazwa)
    if not sciezka.is_file():
        raise BladSekretu(f"{sciezka} nie istnieje: użyj zaloz")
    zapisz_sekret(sciezka, sprawdz_wartosc(nazwa, wartosc), MIEJSCA_POTOKU[grupa].wlasciciel)
    return sciezka


def _kontrola_klucza_publicznego(korzen: Path) -> Iterator[Wynik]:
    sciezka = korzen / KLUCZ_PUBLICZNY_PODPISU
    etykieta = f"pipeline/{sciezka.name}"
    if not sciezka.is_file() or sciezka.is_symlink():
        yield Wynik("blad", f"{etykieta}: brak pliku klucza publicznego")
        return
    stan = sciezka.stat()
    if stat.S_IMODE(stan.st_mode) != TRYB_KLUCZA_PUBLICZNEGO:
        yield Wynik(
            "blad",
            f"{etykieta}: prawa {stat.S_IMODE(stan.st_mode):04o}, wymagane "
            f"{TRYB_KLUCZA_PUBLICZNEGO:04o}",
        )
    if stan.st_uid != _uid_konta("root"):
        yield Wynik("blad", f"{etykieta}: właściciel inny niż root")
    if stan.st_size == 0:
        yield Wynik("blad", f"{etykieta}: plik jest pusty")


def _kontrola_grupy(grupa: str, korzen: Path, teraz: float) -> Iterator[Wynik]:
    miejsce = MIEJSCA_POTOKU[grupa]
    katalog = katalog_grupy(grupa, korzen)
    yield from secrets_check.kontrola_katalogu(katalog, grupa, miejsce.wlasciciel)
    if not katalog.is_dir():
        return
    znane = {s.nazwa: s for s in SEKRETY_POTOKU if s.grupa == grupa}
    for nazwa, sekret in znane.items():
        sciezka = katalog / nazwa
        if not sekret.wymagany and not sciezka.exists() and not sciezka.is_symlink():
            continue
        yield from secrets_check.kontrola_pliku(
            sciezka, f"{grupa}/{nazwa}", miejsce.wlasciciel, sekret.okres_dni, teraz
        )
    for plik in sorted(katalog.iterdir()):
        if plik.name in znane or plik.name.startswith("."):
            continue
        if grupa == "releases":
            yield from secrets_check.kontrola_pliku(
                plik, f"{grupa}/{plik.name}", miejsce.wlasciciel, None, teraz
            )
        else:
            yield Wynik("ostrzezenie", f"{grupa}/{plik.name}: plik poza manifestem sekretów")


def sprawdz(
    korzen: Path = KORZEN_SEKRETOW, grupa: str | None = None, teraz: float | None = None
) -> list[Wynik]:
    """Ustalenia kontroli miejsc potoku (jednego albo wszystkich); pusta lista oznacza zgodność."""
    teraz = time.time() if teraz is None else teraz
    korzen = korzen_sekretow(korzen)
    wyniki: list[Wynik] = []
    for nazwa in MIEJSCA_POTOKU if grupa is None else [grupa]:
        wyniki.extend(_kontrola_grupy(nazwa, korzen, teraz))
    if grupa in (None, "pipeline"):
        wyniki.extend(_kontrola_klucza_publicznego(korzen))
    return wyniki
