"""Polecenie `python -m nexus_releases`: przestawianie kanałów, cofnięcie, lista i sprzątanie."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from .channels import cofnij, przestaw_kanal
from .errors import BladUzycia, BladWydania
from .prune import NAJNOWSZYCH_DOMYSLNIE, sprzataj
from .storage import Magazyn, magazyn_ekosystemu, magazyn_skladnika
from .versions import informacje_o_wersjach

ZMIENNA_REJESTRU = "NEXUS_RELEASES_DIR"
ZMIENNA_BLOKAD = "NEXUS_LOCKS_DIR"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus_releases", description=__doc__)
    parser.add_argument("--releases", type=Path, help=f"katalog wydań (albo {ZMIENNA_REJESTRU})")
    parser.add_argument("--locks", type=Path, help=f"katalog blokad (albo {ZMIENNA_BLOKAD})")
    cel = parser.add_mutually_exclusive_group(required=True)
    cel.add_argument("--component", help="identyfikator składnika")
    cel.add_argument("--ecosystem", action="store_true", help="kanały ekosystemu")
    polecenia = parser.add_subparsers(dest="polecenie", required=True)

    przestaw = polecenia.add_parser("set", help="ustawia kanał na wersję")
    przestaw.add_argument("kanal")
    przestaw.add_argument("wersja")

    wycofaj = polecenia.add_parser("rollback", help="kieruje kanał na poprzednią wersję")
    wycofaj.add_argument("kanal")
    wycofaj.add_argument("numer", nargs="?", type=int, default=1)

    lista = polecenia.add_parser("versions", help="wersje z kanałami i danymi manifestu")
    lista.add_argument("--json", action="store_true")

    czysc = polecenia.add_parser("prune", help="usuwa wersje, których nic nie wskazuje")
    czysc.add_argument("--keep-latest", dest="najnowszych", type=int, default=NAJNOWSZYCH_DOMYSLNIE)
    czysc.add_argument(
        "--execute", dest="wykonaj", action="store_true", help="bez tego tylko podgląd"
    )
    return parser


def _katalog(argument: Path | None, zmienna: str, opis: str) -> Path:
    wartosc = argument or (Path(os.environ[zmienna]) if os.environ.get(zmienna) else None)
    if wartosc is None:
        raise BladUzycia(f"Podaj {opis} (opcja albo zmienna {zmienna}).")
    return wartosc


def _magazyn(argumenty: argparse.Namespace) -> Magazyn:
    rejestr = _katalog(argumenty.releases, ZMIENNA_REJESTRU, "katalog wydań")
    blokady = _katalog(argumenty.locks, ZMIENNA_BLOKAD, "katalog blokad")
    if argumenty.ecosystem:
        return magazyn_ekosystemu(rejestr, blokady)
    return magazyn_skladnika(rejestr, argumenty.component, blokady)


def _wypisz_wersje(magazyn: Magazyn, jako_json: bool) -> None:
    informacje = informacje_o_wersjach(magazyn)
    if jako_json:
        wiersze = [asdict(info) | {"do_cofniecia": info.do_cofniecia} for info in informacje]
        print(json.dumps(wiersze, ensure_ascii=False, indent=2))
        return
    for info in informacje:
        kanaly = ", ".join(info.kanaly) or "-"
        print(
            f"{info.wersja}  {kanaly}  commit={info.commit or '-'}  PR={info.pull_request or '-'}"
        )


def _wykonaj(argumenty: argparse.Namespace) -> None:
    magazyn = _magazyn(argumenty)
    if argumenty.polecenie == "set":
        poprzednia = przestaw_kanal(magazyn, argumenty.kanal, argumenty.wersja)
        print(f"{argumenty.kanal}: {poprzednia or 'brak'} -> {argumenty.wersja}")
    elif argumenty.polecenie == "rollback":
        wycofana, cel = cofnij(magazyn, argumenty.kanal, argumenty.numer)
        print(f"{argumenty.kanal} cofnięty: {wycofana or 'brak'} -> {cel}")
    elif argumenty.polecenie == "versions":
        _wypisz_wersje(magazyn, argumenty.json)
    else:
        usuwane = sprzataj(magazyn, wykonaj=argumenty.wykonaj, najnowszych=argumenty.najnowszych)
        czas = "usunięte" if argumenty.wykonaj else "do usunięcia (podgląd, bez --execute)"
        print(f"{czas}: {len(usuwane)}")
        for wersja in usuwane:
            print(f"  {wersja}")


def main(argv: Sequence[str] | None = None) -> int:
    argumenty = _parser().parse_args(argv)
    try:
        _wykonaj(argumenty)
    except BladWydania as blad:
        print(str(blad), file=sys.stderr)
        return blad.kod_wyjscia
    return 0
