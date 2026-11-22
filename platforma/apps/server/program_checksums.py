# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kontrola sum programów: zainstalowane pliki zgodne ze znacznikiem i z plikiem blokady."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .errors import KOD_ARGUMENTY, KOD_BLAD, BladBlokady
from .programs import KORZEN_PROGRAMOW, PLIK_BLOKADY, Program, wczytaj_blokade

ZNACZNIK = ".sumy-programu.json"
_BLOK = 1 << 20


def suma_pliku(sciezka: Path) -> str:
    skrot = hashlib.sha256()
    with sciezka.open("rb") as plik:
        while kawalek := plik.read(_BLOK):
            skrot.update(kawalek)
    return skrot.hexdigest()


def policz_pliki(katalog: Path) -> dict[str, str]:
    """Spis „ścieżka względna → suma pliku albo `->cel` dowiązania” bez znacznika sum."""
    spis: dict[str, str] = {}
    for korzen, katalogi, pliki in os.walk(katalog):
        katalogi.sort()
        for nazwa in sorted(pliki):
            pelna = Path(korzen, nazwa)
            wzgledna = pelna.relative_to(katalog).as_posix()
            if wzgledna == ZNACZNIK:
                continue
            spis[wzgledna] = f"->{os.readlink(pelna)}" if pelna.is_symlink() else suma_pliku(pelna)
        for nazwa in katalogi:
            pelna = Path(korzen, nazwa)
            if pelna.is_symlink():
                spis[pelna.relative_to(katalog).as_posix()] = f"->{os.readlink(pelna)}"
    return spis


def zapisz_znacznik(program: Program, katalog: Path) -> None:
    """Zapisuje sumę archiwum z blokady i sumy wszystkich plików zainstalowanego programu."""
    znacznik = {
        "program": program.nazwa,
        "wersja": program.wersja,
        "sha256_archiwum": program.sha256,
        "pliki": policz_pliki(katalog),
    }
    sciezka = katalog / ZNACZNIK
    sciezka.write_text(json.dumps(znacznik, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    sciezka.chmod(0o644)


def wczytaj_znacznik(katalog: Path) -> dict | None:
    try:
        return json.loads((katalog / ZNACZNIK).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _rozjazdy_plikow(zapisane: dict[str, str], obecne: dict[str, str]) -> list[str]:
    problemy = [f"zmieniony plik {n}" for n in sorted(zapisane.keys() & obecne.keys())
                if zapisane[n] != obecne[n]]  # fmt: skip
    problemy += [f"brak pliku {n}" for n in sorted(zapisane.keys() - obecne.keys())]
    problemy += [f"obcy plik {n}" for n in sorted(obecne.keys() - zapisane.keys())]
    return problemy


def sprawdz_program(program: Program) -> list[str] | None:
    """None, gdy programu nie zainstalowano; inaczej lista rozbieżności (pusta = zgodny)."""
    if not program.katalog.is_dir():
        return None
    znacznik = wczytaj_znacznik(program.katalog)
    if znacznik is None:
        return [f"brak znacznika {ZNACZNIK}"]
    problemy = []
    if znacznik.get("sha256_archiwum") != program.sha256:
        problemy.append("suma archiwum w znaczniku inna niż w programs.lock.json")
    zapisane = znacznik.get("pliki")
    if not isinstance(zapisane, dict):
        return [*problemy, "znacznik bez spisu plików"]
    return problemy + _rozjazdy_plikow(zapisane, policz_pliki(program.katalog))


@dataclass
class WynikKontroli:
    zgodne: list[str] = field(default_factory=list)
    niezainstalowane: list[str] = field(default_factory=list)
    rozbiezne: dict[str, list[str]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.rozbiezne


def sprawdz_wszystkie(programy: dict[str, Program]) -> WynikKontroli:
    wynik = WynikKontroli()
    for nazwa, program in programy.items():
        problemy = sprawdz_program(program)
        if problemy is None:
            wynik.niezainstalowane.append(nazwa)
        elif problemy:
            wynik.rozbiezne[nazwa] = problemy
        else:
            wynik.zgodne.append(nazwa)
    return wynik


def main(argv: list[str] | None = None) -> int:
    """`python -m server.program_checksums [--blokada PLIK] [--korzen KATALOG]`: kod 1 przy rozbieżności."""
    parser = argparse.ArgumentParser(prog="sumy_programow", description=__doc__)
    parser.add_argument("--blokada", type=Path, default=PLIK_BLOKADY)
    parser.add_argument("--korzen", type=Path, default=KORZEN_PROGRAMOW)
    argumenty = parser.parse_args(argv)
    try:
        programy = wczytaj_blokade(argumenty.blokada, argumenty.korzen)
    except BladBlokady as blad:
        print(f"sumy programów: {blad}", file=sys.stderr)
        return KOD_ARGUMENTY
    wynik = sprawdz_wszystkie(programy)
    for nazwa, problemy in wynik.rozbiezne.items():
        print(f"BŁĄD {nazwa}: " + "; ".join(problemy[:5]), file=sys.stderr)
    if wynik.niezainstalowane:
        print("niezainstalowane: " + ", ".join(wynik.niezainstalowane))
    print(f"zgodne: {len(wynik.zgodne)}, rozbieżne: {len(wynik.rozbiezne)}")
    if not wynik.ok:
        return KOD_BLAD
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
