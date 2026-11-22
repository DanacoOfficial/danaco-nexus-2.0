# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Polecenie `python -m services.render`: jednostki systemd i pliki usług z szablonów.

  jednostki --wartosci PLIK --szablony KATALOG --do KATALOG [--sprawdz] [--bez-naglowka]
      renderuje każdy `*.template` z katalogu szablonów do KATALOGU; z `--sprawdz` niczego nie zapisuje,
      tylko porównuje (kod 1 przy różnicy),
  konfiguracja SZABLON -w PLIK [-w PLIK …] [-o WYNIK] [--tryb 640] [--sprawdz]
      renderuje jeden plik usługi na standardowe wyjście albo do WYNIKU (zapis atomowy).

Kody wyjścia: 0 — zgodnie, 1 — różnica przy `--sprawdz`, 2 — błąd szablonu, wartości albo użycia.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import configs, units
from .errors import BladSzablonu
from .files import czytaj
from .values import wczytaj_wartosci, wczytaj_wiele

KATALOG_USLUG = Path(__file__).resolve().parent


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Jednostki systemd i pliki usług z szablonów.")
    podpolecenia = parser.add_subparsers(dest="polecenie", required=True)

    j = podpolecenia.add_parser("jednostki", help="jednostki systemd (@NAZWA@)")
    j.add_argument("--wartosci", type=Path, required=True, help="plik NAZWA=wartość serwera")
    j.add_argument("--do", dest="cel", type=Path, required=True, help="katalog na gotowe jednostki")
    j.add_argument("--szablony", type=Path, required=True, help="katalog *.template")
    j.add_argument("--sprawdz", action="store_true", help="tylko porównanie z katalogiem --do")
    j.add_argument("--bez-naglowka", action="store_true", help="bez komentarza o pochodzeniu")

    k = podpolecenia.add_parser("konfiguracja", help="plik usługi ({{NAZWA}})")
    k.add_argument("szablon", type=Path)
    k.add_argument("-w", "--wartosci", type=Path, action="append", required=True)
    k.add_argument("-o", "--wynik", type=Path, help="plik wynikowy (bez tego: standardowe wyjście)")
    k.add_argument("--tryb", type=lambda tekst: int(tekst, 8), help="prawa wyniku ósemkowo")
    k.add_argument("--sprawdz", action="store_true", help="tylko porównaj z plikiem wynikowym")
    return parser


def _jednostki(args: argparse.Namespace) -> int:
    zabronione = {KATALOG_USLUG, args.szablony.resolve()}
    if not args.sprawdz and args.cel.resolve() in zabronione:
        raise BladSzablonu(
            f"{args.cel} to katalog szablonów i renderera — renderuj do innego katalogu"
        )
    wartosci = wczytaj_wartosci(args.wartosci)
    wyrenderowane = units.renderuj_katalog(
        args.szablony, wartosci, None if args.bez_naglowka else args.wartosci.name
    )
    if args.sprawdz:
        return 1 if units.porownaj(args.cel, wyrenderowane) else 0
    units.zapisz(args.cel, wyrenderowane)
    return 0


def _konfiguracja(args: argparse.Namespace) -> int:
    tekst = configs.renderuj(czytaj(args.szablon), wczytaj_wiele(args.wartosci))
    if args.sprawdz:
        roznice = configs.porownaj(args.szablon, args.wynik, tekst)
        sys.stdout.writelines(roznice)
        return 1 if roznice else 0
    if args.wynik is None:
        sys.stdout.buffer.write(tekst.encode("utf-8"))
    else:
        configs.zapisz(args.wynik, tekst, args.tryb)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.polecenie == "konfiguracja" and args.sprawdz and args.wynik is None:
        parser.error("--sprawdz wymaga -o WYNIK")
    try:
        return _jednostki(args) if args.polecenie == "jednostki" else _konfiguracja(args)
    except (BladSzablonu, OSError) as blad:
        print(f"Błąd: {blad}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
