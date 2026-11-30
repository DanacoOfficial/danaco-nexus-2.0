# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Instalacja programów z `programs.lock.json`: suma SHA-256 sprawdzana przed rozpakowaniem."""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import tempfile
import urllib.request
from collections.abc import Callable
from pathlib import Path
from urllib.error import URLError

from . import accounts, environments_command, system_settings
from .archive import rozpakuj
from .errors import KOD_ARGUMENTY, BladBlokady, BladInstalacji, BladSumy
from .pipeline import command as pipeline_command
from .program_checksums import sprawdz_program, zapisz_znacznik
from .programs import KORZEN_PROGRAMOW, PLIK_BLOKADY, Program, wczytaj_blokade

_BLOK = 1 << 20
_LIMIT_CZASU_S = 120


class _TylkoHttps(urllib.request.HTTPRedirectHandler):
    """Przekierowanie na adres inny niż HTTPS kończy pobieranie."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise BladInstalacji(f"przekierowanie poza HTTPS: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _pobierz(program: Program, cel: Path) -> None:
    """Pobiera archiwum do `cel`; przerywa, gdy dane przekroczą rozmiar z blokady."""
    otwieracz = urllib.request.build_opener(_TylkoHttps)
    zadanie = urllib.request.Request(program.adres, headers={"User-Agent": "nexus-platform"})  # noqa: S310
    try:
        with otwieracz.open(zadanie, timeout=_LIMIT_CZASU_S) as odpowiedz, cel.open("wb") as plik:
            pobrano = 0
            while kawalek := odpowiedz.read(_BLOK):
                pobrano += len(kawalek)
                if pobrano > program.rozmiar:
                    raise BladSumy(f"{program.nazwa}: pobrane dane większe niż {program.rozmiar} B")
                plik.write(kawalek)
    except (URLError, OSError, TimeoutError) as blad:
        raise BladInstalacji(f"{program.nazwa}: pobieranie nie powiodło się ({blad})") from blad


def sprawdz_sume(program: Program, archiwum: Path) -> None:
    """Odmawia (kod 3), gdy rozmiar albo SHA-256 archiwum różni się od pliku blokady."""
    if archiwum.stat().st_size != program.rozmiar:
        raise BladSumy(f"{program.nazwa}: rozmiar archiwum inny niż w programs.lock.json")
    skrot = hashlib.sha256()
    with archiwum.open("rb") as plik:
        while kawalek := plik.read(_BLOK):
            skrot.update(kawalek)
    if skrot.hexdigest() != program.sha256:
        raise BladSumy(f"{program.nazwa}: suma SHA-256 archiwum niezgodna z programs.lock.json")


def _wypelnij_katalog(program: Program, archiwum: Path, katalog: Path) -> None:
    if program.format == "plik":
        katalog.mkdir(parents=True)
        cel = katalog / (program.nazwa_pliku or program.nazwa)
        shutil.copyfile(archiwum, cel)
        cel.chmod(0o755)
    else:
        rozpakuj(archiwum, program.format, katalog, program.pomin_poziomy)
    zapisz_znacznik(program, katalog)


def zainstaluj_program(
    program: Program,
    archiwum: Path | None = None,
    pobierz: Callable[[Program, Path], None] = _pobierz,
) -> bool:
    """Instaluje program w `program.katalog`; False, gdy ta wersja już stoi i jest zgodna.

    Suma archiwum jest sprawdzana przed jakimkolwiek rozpakowaniem. Katalog powstaje
    w miejscu tymczasowym obok celu i trafia na miejsce jednym `rename(2)`.
    """
    if program.katalog.exists():
        problemy = sprawdz_program(program)
        if problemy:
            raise BladInstalacji(
                f"{program.nazwa}: {program.katalog} istnieje i jest niezgodny: {problemy[0]}"
            )
        return False
    program.katalog.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        dir=program.katalog.parent, prefix=f".{program.wersja}."
    ) as roboczy:
        praca = Path(roboczy)
        zrodlo = archiwum
        if zrodlo is None:
            zrodlo = praca / "archiwum"
            pobierz(program, zrodlo)
        sprawdz_sume(program, zrodlo)
        rozpakowane = praca / "zawartosc"
        _wypelnij_katalog(program, zrodlo, rozpakowane)
        rozpakowane.chmod(0o755)
        os.rename(rozpakowane, program.katalog)
    return True


def _polecenie_programy(argumenty: argparse.Namespace) -> int:
    programy = wczytaj_blokade(argumenty.blokada, argumenty.korzen)
    wybrane = argumenty.program or list(programy)
    nieznane = [n for n in wybrane if n not in programy]
    if nieznane:
        raise BladBlokady(f"programy spoza blokady: {', '.join(nieznane)}")
    wskazane = dict(para.split("=", 1) for para in argumenty.archiwum)
    for nazwa in wybrane:
        archiwum = Path(wskazane[nazwa]) if nazwa in wskazane else None
        zainstalowano = zainstaluj_program(programy[nazwa], archiwum)
        print(
            f"{nazwa} {programy[nazwa].wersja}: {'zainstalowano' if zainstalowano else 'bez zmian'}"
        )
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="instaluj", description=__doc__)
    podpolecenia = parser.add_subparsers(dest="polecenie", required=True)
    programy = podpolecenia.add_parser("programy", help="programy z programs.lock.json")
    programy.add_argument("program", nargs="*", help="nazwy programów (domyślnie wszystkie)")
    programy.add_argument("--blokada", type=Path, default=PLIK_BLOKADY)
    programy.add_argument("--korzen", type=Path, default=KORZEN_PROGRAMOW)
    programy.add_argument("--archiwum", action="append", default=[], metavar="NAZWA=PLIK",
                          help="lokalne archiwum zamiast pobrania (sumę sprawdza tak samo)")  # fmt: skip
    programy.set_defaults(funkcja=_polecenie_programy)
    accounts.dodaj_polecenie(podpolecenia)
    system_settings.dodaj_polecenie(podpolecenia)
    pipeline_command.dodaj_polecenie(podpolecenia)
    environments_command.dodaj_polecenie(podpolecenia)
    return parser


def main(argv: list[str] | None = None) -> int:
    argumenty = _parser().parse_args(argv)
    try:
        return argumenty.funkcja(argumenty)
    except BladInstalacji as blad:
        print(f"instaluj: {blad}", file=sys.stderr)
        return blad.kod
    except ValueError as blad:
        print(f"instaluj: {blad}", file=sys.stderr)
        return KOD_ARGUMENTY


if __name__ == "__main__":
    sys.exit(main())
