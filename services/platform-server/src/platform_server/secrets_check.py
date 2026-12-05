# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/secrets_check.py
# Responsibility:   Implements secrets_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola `sekrety`: obecność nazw z manifestu, prawa, właściciel, wiek i brak sekretów w `.env`."""

from __future__ import annotations

import pwd
import re
import stat
import time
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .secrets_manifest import Sekret, katalog_sekretow, manifest
from .secrets_write import TRYB_KATALOGU, TRYB_PLIKU

SEKUNDY_NA_DOBE = 86400
_SLOWA_SEKRETU = frozenset({"SECRET", "TOKEN", "PASSWORD", "HASLO", "SEKRET", "PRIVATE", "KEY"})
_KONCOWKI_REFERENCJI = ("FILE", "PLIK", "ID")
_WIERSZ_ENV = re.compile(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*")


@dataclass(frozen=True)
class Wynik:
    poziom: str
    komunikat: str


def _blad(komunikat: str) -> Wynik:
    return Wynik("blad", komunikat)


def _ostrzezenie(komunikat: str) -> Wynik:
    return Wynik("ostrzezenie", komunikat)


def _uid(konto: str) -> int | None:
    try:
        return pwd.getpwnam(konto).pw_uid
    except KeyError:
        return None


def kontrola_katalogu(katalog: Path, etykieta: str, wlasciciel: str = "root") -> Iterator[Wynik]:
    if not katalog.is_dir():
        yield _blad(f"{etykieta}: brak katalogu sekrety/")
        return
    stan = katalog.stat()
    if stat.S_IMODE(stan.st_mode) != TRYB_KATALOGU:
        yield _blad(
            f"{etykieta}: katalog sekrety/ ma prawa {stat.S_IMODE(stan.st_mode):04o}, wymagane 0700"
        )
    if stan.st_uid != _uid(wlasciciel):
        yield _blad(f"{etykieta}: katalog sekrety/ nie należy do {wlasciciel}")


def _kontrola_pliku(sekret: Sekret, korzen: Path, teraz: float) -> Iterator[Wynik]:
    etykieta = f"{sekret.srodowisko}/{sekret.skladnik}/{sekret.nazwa}"
    yield from kontrola_pliku(
        sekret.sciezka(korzen), etykieta, sekret.wlasciciel, sekret.okres_dni, teraz
    )


def kontrola_pliku(
    sciezka: Path, etykieta: str, wlasciciel: str, okres_dni: int | None, teraz: float
) -> Iterator[Wynik]:
    if not sciezka.exists() and not sciezka.is_symlink():
        yield _blad(f"{etykieta}: brak pliku")
        return
    stan = sciezka.lstat()
    if not stat.S_ISREG(stan.st_mode):
        yield _blad(f"{etykieta}: to nie jest zwykły plik")
        return
    if stat.S_IMODE(stan.st_mode) != TRYB_PLIKU:
        yield _blad(f"{etykieta}: prawa {stat.S_IMODE(stan.st_mode):04o}, wymagane 0600")
    if stan.st_uid != _uid(wlasciciel):
        yield _blad(f"{etykieta}: właściciel inny niż {wlasciciel}")
    if stan.st_size == 0:
        yield _blad(f"{etykieta}: plik jest pusty")
    wiek = (teraz - stan.st_mtime) / SEKUNDY_NA_DOBE
    if okres_dni is not None and wiek > okres_dni:
        yield _ostrzezenie(f"{etykieta}: wiek {int(wiek)} dni przekracza okres rotacji {okres_dni}")


def _nadmiarowe(sekrety: list[Sekret], korzen: Path) -> Iterator[Wynik]:
    pierwszy = sekrety[0]
    katalog = katalog_sekretow(korzen, pierwszy.srodowisko, pierwszy.skladnik)
    if not katalog.is_dir():
        return
    znane = {s.nazwa for s in sekrety}
    for plik in sorted(katalog.iterdir()):
        if plik.name not in znane and not plik.name.startswith("."):
            yield _ostrzezenie(
                f"{pierwszy.srodowisko}/{pierwszy.skladnik}/{plik.name}: plik poza manifestem sekretów"
            )


def _wartosc_sekretu_w_env(klucz: str) -> bool:
    czesci = klucz.upper().split("_")
    return bool(_SLOWA_SEKRETU & set(czesci)) and czesci[-1] not in _KONCOWKI_REFERENCJI


def sekrety_w_env(katalog: Path) -> Iterator[Wynik]:
    """Wiersze `.env` o nazwie wskazującej na sekret, ale bez końcówki `_FILE`; wartości nie są cytowane."""
    for plik in sorted(katalog.glob("*.env")):
        for numer, wiersz in enumerate(plik.read_text(encoding="utf-8").splitlines(), start=1):
            dopasowanie = _WIERSZ_ENV.fullmatch(wiersz)
            if (
                dopasowanie
                and dopasowanie.group(2)
                and _wartosc_sekretu_w_env(dopasowanie.group(1))
            ):
                yield _blad(
                    f"{plik}:{numer}: {dopasowanie.group(1)} trzyma wartość; w .env wolno tylko "
                    "nazwę pliku sekretu (zmienna *_FILE)"
                )


def sprawdz(
    rejestr: Iterable[dict[str, Any]],
    korzen: Path,
    srodowiska: Iterable[str],
    skladnik: str | None = None,
    teraz: float | None = None,
) -> list[Wynik]:
    """Wszystkie ustalenia kontroli; pusta lista oznacza zgodność."""
    teraz = time.time() if teraz is None else teraz
    wyniki: list[Wynik] = []
    wedlug_miejsca: dict[tuple[str, str], list[Sekret]] = {}
    for sekret in manifest(rejestr, srodowiska):
        if skladnik is None or sekret.skladnik == skladnik:
            wedlug_miejsca.setdefault((sekret.srodowisko, sekret.skladnik), []).append(sekret)
    for (srodowisko, id_skladnika), sekrety in wedlug_miejsca.items():
        etykieta = f"{srodowisko}/{id_skladnika}"
        wyniki.extend(
            kontrola_katalogu(katalog_sekretow(korzen, srodowisko, id_skladnika), etykieta)
        )
        for sekret in sekrety:
            wyniki.extend(_kontrola_pliku(sekret, korzen, teraz))
        wyniki.extend(_nadmiarowe(sekrety, korzen))
        konfiguracja = korzen / srodowisko / id_skladnika / "konfiguracja"
        if konfiguracja.is_dir():
            wyniki.extend(sekrety_w_env(konfiguracja))
    return wyniki


def czy_zgodne(wyniki: Iterable[Wynik]) -> bool:
    return not any(wynik.poziom == "blad" for wynik in wyniki)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
