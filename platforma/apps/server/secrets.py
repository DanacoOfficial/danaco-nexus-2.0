# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Polecenie `python -m server.secrets`: zakładanie, rotacja i kontrola sekretów składników.

  zaloz  ID NAZWA [--srodowisko S] [--generuj]   nowy sekret; wartość ze standardowego wejścia
  rotuj  ID NAZWA [--srodowisko S] [--generuj]   nowa wartość istniejącego sekretu
  usun   ID NAZWA-previous [--srodowisko S]      kończy okres nakładania: poprzedni = bieżący
  sprawdz [ID] [--srodowisko S]                  prawa, właściciel, wiek, obecność nazw, `.env`
  przygotuj-pipeline                             katalogi klucza podpisu i tokenów potoku (root)
  poswiadczenia ID [--srodowisko S]              wiersze LoadCredential= dla jednostek składnika
  przenies --zrodlo KATALOG [--srodowisko S] [--wykonaj]   pliki z `produkcja/konfiguracja`

Zamiast ID składnika `zaloz`, `rotuj` i `sprawdz` przyjmują miejsca potoku: `pipeline` (klucz podpisu
wydań, token publikacji) i `releases` (klucze podpisu klientów); `sprawdz` bez ID obejmuje składniki
i wszystkie miejsca potoku.

Wartość jest czytana z terminala bez echa (`getpass`) albo ze standardowego wejścia; nigdy nie
trafia na ekran, do dziennika ani do argumentów procesu. `--generuj` zakłada klucz prywatny ES256
klienta usługi i wypisuje wyłącznie klucz publiczny do rejestru klientów `nexus-identity`.

Polecenia zapisu działają wyłącznie jako root i po zapisie restartują składnik (bez `sudo`) oraz
czekają na `GET /health/ready`; `--bez-restartu` pomija restart.

Kody wyjścia: 0 — wykonano albo kontrola bez błędów, 1 — kontrola wykryła błędy, 2 — błąd użycia
albo konto inne niż root, 3 — brak uprawnień do restartu (sekret zapisano), 4 — wartość odrzucona
(nic nie zapisano), 5 — składnik nie wstał po restarcie (sekret zapisano).
"""

from __future__ import annotations

import argparse
import getpass
import os
import re
import sys
from pathlib import Path
from typing import Any

from services.registry import SRODOWISKA, wczytaj_rejestr

from . import secrets_pipeline
from .credentials import wiersze_load_credential
from .secrets_check import Wynik, czy_zgodne, sprawdz
from .secrets_manifest import KORZEN_SRODOWISK, POPRZEDNI, Sekret, klucz_uslugi, znajdz
from .secrets_migrate import przenies
from .secrets_patterns import check_pattern, load_patterns, manifest_path
from .secrets_restart import restart_component
from .secrets_write import BladSekretu, sprawdz_wartosc, zapisz_sekret
from .service_keys import generuj_klucz_es256


def _sekret(rejestr: list[dict[str, Any]], srodowisko: str, skladnik: str, nazwa: str) -> Sekret:
    sekret = znajdz(rejestr, srodowisko, skladnik, nazwa)
    if sekret is None:
        raise BladSekretu(f"{skladnik}/{nazwa}: nazwy nie ma w manifeście sekretów rejestru")
    return sekret


def _tresc(sekret: Sekret, wartosc: str, wzorce: dict[str, re.Pattern[str]] | None) -> str:
    tresc = sprawdz_wartosc(sekret.nazwa, wartosc)
    check_pattern(sekret.nazwa, tresc, wzorce or {})
    return tresc


def _zapisz(
    sekret: Sekret, korzen: Path, wartosc: str, wzorce: dict[str, re.Pattern[str]] | None
) -> None:
    zapisz_sekret(sekret.sciezka(korzen), _tresc(sekret, wartosc, wzorce), sekret.wlasciciel)


def zaloz(
    rejestr: list[dict[str, Any]],
    korzen: Path,
    srodowisko: str,
    skladnik: str,
    nazwa: str,
    wartosc: str,
    wzorce: dict[str, re.Pattern[str]] | None = None,
) -> Path:
    """Zakłada nowy sekret; istniejący plik wymaga `rotuj`, żeby nie nadpisać go przypadkiem.

    Gdy manifest ma `<nazwa>-previous`, powstaje on od razu z tą samą wartością: jednostka ładuje
    plik przez `LoadCredential=`, a systemd nie uruchomi usługi bez istniejącego pliku."""
    sekret = _sekret(rejestr, srodowisko, skladnik, nazwa)
    sciezka = sekret.sciezka(korzen)
    if sciezka.exists():
        raise BladSekretu(f"{sciezka} już istnieje: użyj rotuj")
    tresc = _tresc(sekret, wartosc, wzorce)
    poprzedni = znajdz(rejestr, srodowisko, skladnik, nazwa + POPRZEDNI)
    if poprzedni is not None and not poprzedni.sciezka(korzen).exists():
        zapisz_sekret(poprzedni.sciezka(korzen), tresc, poprzedni.wlasciciel)
    zapisz_sekret(sciezka, tresc, sekret.wlasciciel)
    return sciezka


def rotuj(
    rejestr: list[dict[str, Any]],
    korzen: Path,
    srodowisko: str,
    skladnik: str,
    nazwa: str,
    wartosc: str,
    wzorce: dict[str, re.Pattern[str]] | None = None,
) -> Path:
    """Zamienia wartość sekretu; gdy manifest ma `<nazwa>-previous`, stara wartość przechodzi tam."""
    sekret = _sekret(rejestr, srodowisko, skladnik, nazwa)
    sciezka = sekret.sciezka(korzen)
    if not sciezka.is_file():
        raise BladSekretu(f"{sciezka} nie istnieje: użyj zaloz")
    poprzedni = znajdz(rejestr, srodowisko, skladnik, nazwa + POPRZEDNI)
    nowa = _tresc(sekret, wartosc, wzorce)
    if poprzedni is not None:
        zapisz_sekret(
            poprzedni.sciezka(korzen), sciezka.read_text(encoding="utf-8"), poprzedni.wlasciciel
        )
    zapisz_sekret(sciezka, nowa, sekret.wlasciciel)
    return sciezka


def usun(
    rejestr: list[dict[str, Any]], korzen: Path, srodowisko: str, skladnik: str, nazwa: str
) -> Path:
    """Kończy okres nakładania: `<nazwa>-previous` dostaje bieżącą wartość, więc stara przestaje
    obowiązywać, a plik zostaje na miejscu dla `LoadCredential=`."""
    if not nazwa.endswith(POPRZEDNI):
        raise BladSekretu(f"{nazwa}: usunąć można tylko poprzednią wartość ({POPRZEDNI})")
    poprzedni = _sekret(rejestr, srodowisko, skladnik, nazwa)
    biezacy = _sekret(rejestr, srodowisko, skladnik, nazwa.removesuffix(POPRZEDNI))
    if not biezacy.sciezka(korzen).is_file():
        raise BladSekretu(f"{biezacy.sciezka(korzen)} nie istnieje: użyj zaloz")
    zapisz_sekret(
        poprzedni.sciezka(korzen),
        biezacy.sciezka(korzen).read_text(encoding="utf-8"),
        poprzedni.wlasciciel,
    )
    return poprzedni.sciezka(korzen)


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


def czy_root() -> bool:
    return os.geteuid() == 0


def _zapis_potoku(args: argparse.Namespace) -> int:
    if args.polecenie == "usun":
        raise BladSekretu("usun dotyczy sekretów składników z poprzednią wartością, nie potoku")
    if args.generuj:
        raise BladSekretu("--generuj dotyczy kluczy klientów usług, nie sekretów potoku")
    operacja = secrets_pipeline.zaloz if args.polecenie == "zaloz" else secrets_pipeline.rotuj
    sciezka = operacja(args.korzen, args.skladnik, args.nazwa, _wartosc_z_wejscia(args.nazwa))
    print(f"ZAPISANO {sciezka}")
    return 0


def _zapis_polecenia(args: argparse.Namespace) -> int:
    if secrets_pipeline.grupa_potoku(args.skladnik):
        return _zapis_potoku(args)
    rejestr = wczytaj_rejestr()
    if args.polecenie == "usun":
        sciezka = usun(rejestr, args.korzen, args.srodowisko, args.skladnik, args.nazwa)
        publiczny = None
    else:
        wartosc, publiczny = _wartosc(args)
        wzorce = load_patterns(manifest_path(args.korzen, args.srodowisko, args.skladnik))
        operacja = zaloz if args.polecenie == "zaloz" else rotuj
        sciezka = operacja(
            rejestr, args.korzen, args.srodowisko, args.skladnik, args.nazwa, wartosc, wzorce
        )
    print(f"ZAPISANO {sciezka}")
    if publiczny is not None:
        print("KLUCZ PUBLICZNY (do rejestru klientów nexus-identity):")
        print(publiczny, end="")
    if not args.bez_restartu:
        skladnik = next(s for s in rejestr if s["id_kodu"] == args.skladnik)
        print(f"ZRESTARTOWANO {restart_component(skladnik, args.srodowisko)}")
    return 0


ZAPIS = ("zaloz", "rotuj", "usun")
ETYKIETY_POZIOMOW = {"blad": "BŁĄD", "ostrzezenie": "OSTRZEŻENIE"}


def _wyniki_kontroli(args: argparse.Namespace) -> list[Wynik]:
    if args.skladnik is not None and secrets_pipeline.grupa_potoku(args.skladnik):
        return secrets_pipeline.sprawdz(args.korzen, args.skladnik)
    wyniki = sprawdz(wczytaj_rejestr(), args.korzen, [args.srodowisko], args.skladnik)
    if args.skladnik is None:
        wyniki += secrets_pipeline.sprawdz(args.korzen)
    return wyniki


def _kontrola(args: argparse.Namespace) -> int:
    wyniki = _wyniki_kontroli(args)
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


def _przygotowanie_potoku(args: argparse.Namespace) -> int:
    for sciezka in secrets_pipeline.przygotuj_katalogi(args.korzen):
        print(f"USTAWIONO {sciezka}")
    print("OK")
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
    for nazwa in ("zaloz", "rotuj", "usun"):
        p = podpolecenia.add_parser(nazwa)
        p.add_argument("skladnik", metavar="ID")
        p.add_argument("nazwa", metavar="NAZWA")
        p.add_argument("--srodowisko", choices=SRODOWISKA, default="produkcja")
        p.add_argument("--bez-restartu", action="store_true", help="nie restartuj składnika")
        if nazwa != "usun":
            p.add_argument("--generuj", action="store_true", help="klucz ES256 klienta usługi")
    kontrola = podpolecenia.add_parser("sprawdz")
    kontrola.add_argument("skladnik", metavar="ID", nargs="?")
    kontrola.add_argument("--srodowisko", choices=SRODOWISKA, default="produkcja")
    poswiadczenia = podpolecenia.add_parser("poswiadczenia")
    poswiadczenia.add_argument("skladnik", metavar="ID")
    poswiadczenia.add_argument("--srodowisko", choices=SRODOWISKA, default="produkcja")
    podpolecenia.add_parser("przygotuj-pipeline")
    przenoszenie = podpolecenia.add_parser("przenies")
    przenoszenie.add_argument("--zrodlo", type=Path, required=True)
    przenoszenie.add_argument("--srodowisko", choices=SRODOWISKA, default="produkcja")
    przenoszenie.add_argument("--wykonaj", action="store_true", help="bez tego tylko plan")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.polecenie in ZAPIS and not czy_root():
            raise BladSekretu("zapis sekretów wymaga konta root")
        if args.polecenie == "sprawdz":
            return _kontrola(args)
        if args.polecenie == "poswiadczenia":
            return _poswiadczenia(args)
        if args.polecenie == "przygotuj-pipeline":
            return _przygotowanie_potoku(args)
        if args.polecenie == "przenies":
            return _przeniesienie(args)
        return _zapis_polecenia(args)
    except BladSekretu as blad:
        print(f"BŁĄD {blad}", file=sys.stderr)
        return blad.exit_code


if __name__ == "__main__":
    sys.exit(main())
