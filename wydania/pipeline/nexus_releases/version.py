# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Niezmienna wersja składnika: manifest sum SHA-256, weryfikacja i utwardzenie."""

from __future__ import annotations

import hashlib
import os
import stat
from pathlib import Path

from .errors import BladIntegralnosci, BladWydania

NAZWA_MANIFESTU = "MANIFEST.sha256"
KATALOG_SRODOWISKA_PYTHON = ".venv"
_BLOK = 1024 * 1024
_ZAPIS = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


def suma_pliku(sciezka: Path) -> str:
    skrot = hashlib.sha256()
    with sciezka.open("rb") as plik:
        while blok := plik.read(_BLOK):
            skrot.update(blok)
    return skrot.hexdigest()


def oblicz_sumy(pliki: Path) -> dict[str, str]:
    """Sumy zwykłych plików drzewa (bez dowiązań i bez `.venv` w korzeniu) w kolejności bajtowej.

    `.venv` powstaje przy przyjęciu z blokady i ma bezwzględne ścieżki interpretera, więc nie
    należy do sum artefaktu; jego zgodność z blokadą sprawdza `venv.check_conformance`.
    """
    sumy: dict[str, str] = {}
    for katalog, podkatalogi, nazwy in os.walk(pliki):
        if Path(katalog) == pliki:
            podkatalogi[:] = [nazwa for nazwa in podkatalogi if nazwa != KATALOG_SRODOWISKA_PYTHON]
        for nazwa in nazwy:
            sciezka = Path(katalog, nazwa)
            if not sciezka.is_symlink():
                sumy[sciezka.relative_to(pliki).as_posix()] = suma_pliku(sciezka)
    return dict(sorted(sumy.items(), key=lambda wpis: wpis[0].encode()))


def zapisz_manifest(pliki: Path, manifest: Path) -> str:
    """Zapisuje manifest w formacie `sha256sum` i zwraca sumę samego manifestu.

    Zapis przez plik tymczasowy: czytelnik nie zobaczy niepełnego manifestu.
    """
    wiersze = (f"{suma}  ./{sciezka}\n" for sciezka, suma in oblicz_sumy(pliki).items())
    tymczasowy = manifest.with_name(f".{manifest.name}.nowy")
    tymczasowy.write_text("".join(wiersze), encoding="utf-8")
    os.replace(tymczasowy, manifest)
    return suma_pliku(manifest)


def odczytaj_manifest(manifest: Path) -> dict[str, str]:
    wpisy: dict[str, str] = {}
    for numer, wiersz in enumerate(manifest.read_text(encoding="utf-8").splitlines(), start=1):
        suma, rozdzielacz, sciezka = wiersz.partition("  ")
        if len(suma) != 64 or not rozdzielacz or not sciezka:
            raise BladIntegralnosci(f"{manifest}: niepoprawny wiersz {numer}.")
        wpisy[sciezka.removeprefix("./")] = suma
    return wpisy


def weryfikuj_manifest(pliki: Path, manifest: Path, suma_manifestu: str | None = None) -> None:
    """Sprawdza, że drzewo `pliki` odpowiada manifestowi (i sumie manifestu, gdy podana)."""
    if suma_manifestu is not None and suma_pliku(manifest) != suma_manifestu:
        raise BladIntegralnosci(f"Suma {manifest} różni się od zapisanej w manifeście wydania.")
    oczekiwane = odczytaj_manifest(manifest)
    rzeczywiste = oblicz_sumy(pliki)
    brakuje = sorted(oczekiwane.keys() - rzeczywiste.keys())
    nadmiar = sorted(rzeczywiste.keys() - oczekiwane.keys())
    wspolne = oczekiwane.keys() & rzeczywiste.keys()
    zmienione = sorted(
        sciezka for sciezka in wspolne if oczekiwane[sciezka] != rzeczywiste[sciezka]
    )
    if brakuje or nadmiar or zmienione:
        raise BladIntegralnosci(
            f"Wersja różni się od manifestu: brakuje {brakuje}, zmienione {zmienione}, "
            f"nadmiarowe {nadmiar}."
        )


def utwardz(katalog: Path) -> None:
    """Odbiera prawo zapisu w całym drzewie; zmianę właściciela na root robi nakładka serwera."""
    for korzen, katalogi, nazwy in os.walk(katalog, topdown=False):
        for nazwa in [*nazwy, *katalogi]:
            sciezka = Path(korzen, nazwa)
            if not sciezka.is_symlink():
                _odbierz_zapis(sciezka)
    _odbierz_zapis(katalog)


def _odbierz_zapis(sciezka: Path) -> None:
    sciezka.chmod(stat.S_IMODE(sciezka.stat().st_mode) & ~_ZAPIS)


def utrwal(tymczasowa: Path, docelowa: Path) -> None:
    """Utwardza wersję w katalogu `<wersja>.tmp` i przemianowuje ją na `<wersja>` (rename(2))."""
    if docelowa.exists():
        raise BladWydania(f"Wersja {docelowa.name} już istnieje; wersje są niezmienne.")
    utwardz(tymczasowa)
    os.rename(tymczasowa, docelowa)
