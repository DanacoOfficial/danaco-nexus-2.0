# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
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
from .errors import BladIntegralnosci, BladUzycia, BladWydania
from .gate.cli import main as gate_main
from .prune import NAJNOWSZYCH_DOMYSLNIE, sprzataj
from .release_cli import main_accept, main_artifact
from .release_integrity import ZAKRES_EKOSYSTEMU, VersionCheck, check_registry, check_store
from .repository.cli import main as repository_main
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
    cel.add_argument("--all", action="store_true", help="wszystkie składniki i ekosystem (check)")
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

    kontrola = polecenia.add_parser(
        "check", help="sprawdza sumy każdej wersji wskazanej kanałem (kod 1 przy rozbieżności)"
    )
    kontrola.add_argument("--json", action="store_true")
    return parser


def _katalog(argument: Path | None, zmienna: str, opis: str) -> Path:
    wartosc = argument or (Path(os.environ[zmienna]) if os.environ.get(zmienna) else None)
    if wartosc is None:
        raise BladUzycia(f"Podaj {opis} (opcja albo zmienna {zmienna}).")
    return wartosc


def _magazyn(argumenty: argparse.Namespace) -> Magazyn:
    if argumenty.all:
        raise BladUzycia("--all dotyczy tylko polecenia check.")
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


def _wypisz_kontrole(wyniki: list[VersionCheck], jako_json: bool) -> None:
    if jako_json:
        print(
            json.dumps([asdict(wynik) | {"ok": wynik.ok} for wynik in wyniki], ensure_ascii=False)
        )
        return
    for wynik in wyniki:
        stan = "OK" if wynik.ok else f"BŁĄD: {wynik.problem}"
        print(f"{wynik.scope}  {wynik.version}  {', '.join(wynik.channels)}  {stan}")
    niezgodne = sum(1 for wynik in wyniki if not wynik.ok)
    print(f"sprawdzone wersje: {len(wyniki)}, niezgodne: {niezgodne}")


def _kontroluj(argumenty: argparse.Namespace) -> int:
    rejestr = _katalog(argumenty.releases, ZMIENNA_REJESTRU, "katalog wydań")
    blokady = _katalog(argumenty.locks, ZMIENNA_BLOKAD, "katalog blokad")
    if argumenty.all:
        wyniki = check_registry(rejestr, blokady)
    elif argumenty.ecosystem:
        wyniki = check_store(magazyn_ekosystemu(rejestr, blokady), ZAKRES_EKOSYSTEMU)
    else:
        magazyn = magazyn_skladnika(rejestr, argumenty.component, blokady)
        wyniki = check_store(magazyn, f"apps/{argumenty.component}")
    _wypisz_kontrole(wyniki, argumenty.json)
    return 0 if all(wynik.ok for wynik in wyniki) else BladIntegralnosci.kod_wyjscia


def _okno_cofniecia(argumenty: argparse.Namespace) -> tuple[Magazyn, str] | None:
    """Ekosystem, którego zamki chronią wersje sprzątanego składnika; dla ekosystemu brak."""
    if argumenty.ecosystem:
        return None
    rejestr = _katalog(argumenty.releases, ZMIENNA_REJESTRU, "katalog wydań")
    blokady = _katalog(argumenty.locks, ZMIENNA_BLOKAD, "katalog blokad")
    return magazyn_ekosystemu(rejestr, blokady), argumenty.component


def _wykonaj(argumenty: argparse.Namespace) -> int:
    if argumenty.polecenie == "check":
        return _kontroluj(argumenty)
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
        usuwane = sprzataj(
            magazyn,
            wykonaj=argumenty.wykonaj,
            okno_cofniecia=_okno_cofniecia(argumenty),
            najnowszych=argumenty.najnowszych,
        )
        czas = "usunięte" if argumenty.wykonaj else "do usunięcia (podgląd, bez --execute)"
        print(f"{czas}: {len(usuwane)}")
        for wersja in usuwane:
            print(f"  {wersja}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["gate"]:
        return gate_main(argv[1:])
    if argv[:1] == ["repository"]:
        return repository_main(argv[1:])
    if argv[:1] == ["artifact"]:
        return main_artifact(argv[1:])
    if argv[:1] == ["accept"]:
        return main_accept(argv[1:])
    argumenty = _parser().parse_args(argv)
    try:
        return _wykonaj(argumenty)
    except BladWydania as blad:
        print(str(blad), file=sys.stderr)
        return blad.kod_wyjscia
