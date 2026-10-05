"""Polecenie `python -m serwer.sekrety`: zakładanie, rotacja i kontrola sekretów składników.

  zaloz  ID NAZWA [--srodowisko S] [--generuj]   nowy sekret; wartość ze standardowego wejścia
  rotuj  ID NAZWA [--srodowisko S] [--generuj]   nowa wartość istniejącego sekretu
  sprawdz [ID] [--srodowisko S]                  prawa, właściciel, wiek, obecność nazw, `.env`
  poswiadczenia ID [--srodowisko S]              wiersze LoadCredential= dla jednostek składnika
  przenies --zrodlo KATALOG [--srodowisko S] [--wykonaj]   pliki z `produkcja/konfiguracja`

Wartość jest czytana z terminala bez echa (`getpass`) albo ze standardowego wejścia; nigdy nie
trafia na ekran, do dziennika ani do argumentów procesu. `--generuj` zakłada klucz prywatny ES256
klienta usługi i wypisuje wyłącznie klucz publiczny do rejestru klientów `nexus-identity`.

Kody wyjścia: 0 — wykonano albo kontrola bez błędów, 1 — kontrola wykryła błędy, 2 — błąd użycia.
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path
from typing import Any

from uslugi.rejestr import SRODOWISKA, wczytaj_rejestr

from .klucze_uslugi import generuj_klucz_es256
from .poswiadczenia import wiersze_load_credential
from .sekrety_kontrola import czy_zgodne, sprawdz
from .sekrety_manifest import KORZEN_SRODOWISK, POPRZEDNI, Sekret, klucz_uslugi, znajdz
from .sekrety_przenies import przenies
from .sekrety_zapis import BladSekretu, sprawdz_wartosc, zapisz_sekret


def _sekret(rejestr: list[dict[str, Any]], srodowisko: str, skladnik: str, nazwa: str) -> Sekret:
    sekret = znajdz(rejestr, srodowisko, skladnik, nazwa)
    if sekret is None:
        raise BladSekretu(f"{skladnik}/{nazwa}: nazwy nie ma w manifeście sekretów rejestru")
    return sekret


def _zapisz(sekret: Sekret, korzen: Path, wartosc: str) -> None:
    zapisz_sekret(sekret.sciezka(korzen), sprawdz_wartosc(sekret.nazwa, wartosc), sekret.wlasciciel)


def zaloz(
    rejestr: list[dict[str, Any]],
    korzen: Path,
    srodowisko: str,
    skladnik: str,
    nazwa: str,
    wartosc: str,
) -> Path:
    """Zakłada nowy sekret; istniejący plik wymaga `rotuj`, żeby nie nadpisać go przypadkiem."""
    sekret = _sekret(rejestr, srodowisko, skladnik, nazwa)
    sciezka = sekret.sciezka(korzen)
    if sciezka.exists():
        raise BladSekretu(f"{sciezka} już istnieje: użyj rotuj")
    _zapisz(sekret, korzen, wartosc)
    return sciezka


def rotuj(
    rejestr: list[dict[str, Any]],
    korzen: Path,
    srodowisko: str,
    skladnik: str,
    nazwa: str,
    wartosc: str,
) -> Path:
    """Zamienia wartość sekretu; gdy manifest ma `<nazwa>-previous`, stara wartość przechodzi tam."""
    sekret = _sekret(rejestr, srodowisko, skladnik, nazwa)
    sciezka = sekret.sciezka(korzen)
    if not sciezka.is_file():
        raise BladSekretu(f"{sciezka} nie istnieje: użyj zaloz")
    poprzedni = znajdz(rejestr, srodowisko, skladnik, nazwa + POPRZEDNI)
    nowa = sprawdz_wartosc(nazwa, wartosc)
    if poprzedni is not None:
        zapisz_sekret(
            poprzedni.sciezka(korzen), sciezka.read_text(encoding="utf-8"), poprzedni.wlasciciel
        )
    zapisz_sekret(sciezka, nowa, sekret.wlasciciel)
    return sciezka


def _wartosc_z_wejscia(nazwa: str) -> str:
    if sys.stdin.isatty():
        return getpass.getpass(f"Wartość {nazwa} (bez echa): ")
    return sys.stdin.read()


def _wartosc(args: argparse.Namespace) -> tuple[str, str | None]:
    """Wartość do zapisu i klucz publiczny (tylko przy `--generuj`)."""
    if not args.generuj:
        return _wartosc_z_wejscia(args.nazwa), None
    if not klucz_uslugi(args.nazwa):
        raise BladSekretu(f"--generuj dotyczy kluczy klientów usług, nie {args.nazwa}")
    return generuj_klucz_es256()


def _zapis_polecenia(args: argparse.Namespace) -> int:
    rejestr = wczytaj_rejestr()
    wartosc, publiczny = _wartosc(args)
    operacja = zaloz if args.polecenie == "zaloz" else rotuj
    sciezka = operacja(rejestr, args.korzen, args.srodowisko, args.skladnik, args.nazwa, wartosc)
    print(f"ZAPISANO {sciezka}")
    if publiczny is not None:
        print("KLUCZ PUBLICZNY (do rejestru klientów nexus-identity):")
        print(publiczny, end="")
    return 0


ETYKIETY_POZIOMOW = {"blad": "BŁĄD", "ostrzezenie": "OSTRZEŻENIE"}


def _kontrola(args: argparse.Namespace) -> int:
    wyniki = sprawdz(wczytaj_rejestr(), args.korzen, [args.srodowisko], args.skladnik)
    for wynik in wyniki:
        print(f"{ETYKIETY_POZIOMOW[wynik.poziom]} {wynik.komunikat}")
    zgodne = czy_zgodne(wyniki)
    print("OK" if zgodne else "NIEZGODNE")
    return 0 if zgodne else 1


def _poswiadczenia(args: argparse.Namespace) -> int:
    skladniki = [s for s in wczytaj_rejestr() if s["id_kodu"] == args.skladnik]
    if not skladniki:
        raise BladSekretu(f"{args.skladnik}: nie ma takiego składnika w rejestrze")
    print("\n".join(wiersze_load_credential(skladniki[0], args.srodowisko, args.korzen)))
    return 0


def _przeniesienie(args: argparse.Namespace) -> int:
    kroki = przenies(wczytaj_rejestr(), args.zrodlo, args.korzen, args.srodowisko, args.wykonaj)
    for krok in kroki:
        cele = ", ".join(f"{c.srodowisko}/{c.skladnik}/{c.nazwa}" for c in krok.cele)
        print(f"{krok.wynik.upper()} {krok.zrodlo.name} -> {cele or '-'}")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sekrety składników Nexusa.")
    parser.add_argument("--korzen", type=Path, default=KORZEN_SRODOWISK, help=argparse.SUPPRESS)
    podpolecenia = parser.add_subparsers(dest="polecenie", required=True)
    for nazwa in ("zaloz", "rotuj"):
        p = podpolecenia.add_parser(nazwa)
        p.add_argument("skladnik", metavar="ID")
        p.add_argument("nazwa", metavar="NAZWA")
        p.add_argument("--srodowisko", choices=SRODOWISKA, default="produkcja")
        p.add_argument("--generuj", action="store_true", help="klucz ES256 klienta usługi")
    kontrola = podpolecenia.add_parser("sprawdz")
    kontrola.add_argument("skladnik", metavar="ID", nargs="?")
    kontrola.add_argument("--srodowisko", choices=SRODOWISKA, default="produkcja")
    poswiadczenia = podpolecenia.add_parser("poswiadczenia")
    poswiadczenia.add_argument("skladnik", metavar="ID")
    poswiadczenia.add_argument("--srodowisko", choices=SRODOWISKA, default="produkcja")
    przenoszenie = podpolecenia.add_parser("przenies")
    przenoszenie.add_argument("--zrodlo", type=Path, required=True)
    przenoszenie.add_argument("--srodowisko", choices=SRODOWISKA, default="produkcja")
    przenoszenie.add_argument("--wykonaj", action="store_true", help="bez tego tylko plan")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.polecenie == "sprawdz":
            return _kontrola(args)
        if args.polecenie == "poswiadczenia":
            return _poswiadczenia(args)
        if args.polecenie == "przenies":
            return _przeniesienie(args)
        return _zapis_polecenia(args)
    except BladSekretu as blad:
        print(f"BŁĄD {blad}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
