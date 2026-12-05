# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/valkey_acl.py
# Responsibility:   Implements valkey_acl.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `python -m server.valkey_acl`: użytkownicy ACL instancji Valkey z rejestru.

  hasla       INSTANCJA [--wykonaj]            brakujące hasła (bez `--wykonaj` tylko plan)
  render      INSTANCJA [-o PLIK] [--sprawdz] [--grupa GRUPA]   `users.acl` ze skrótów haseł
  kontrola    INSTANCJA [--plik PLIK] [--gniazdo GNIAZDO]       kontrola `valkey acl`
  zaladuj     INSTANCJA --gniazdo GNIAZDO                       `ACL LOAD` jako administrator instancji

Hasła nie trafiają na ekran, do dziennika ani do argumentów procesu. Kody wyjścia: 0 — wykonano
albo kontrola bez problemów, 1 — kontrola wykryła problem albo plik różni się od renderu, 2 — błąd użycia.
"""

from __future__ import annotations

import argparse
import secrets
import shutil
import sys
from pathlib import Path
from typing import Any

from .errors import BladSzablonu
from .files import czytaj, roznica, zapisz_atomowo
from .registry import wczytaj_rejestr
from .secrets_manifest import KORZEN_SRODOWISK, katalog_danych_wspolnych, katalog_wspolny, znajdz
from .secrets_write import BladSekretu, sprawdz_wartosc, zapisz_sekret
from .valkey_acl_check import kontrola_gniazda, kontrola_pliku
from .valkey_client import BladOdpowiedzi, jako_uzytkownik
from .valkey_users import (
    INSTANCJE,
    KATALOG_INSTANCJI,
    UZYTKOWNIK_ADMINISTRATORA,
    UzytkownikValkey,
    renderuj_acl,
    uzytkownicy,
)

NAZWA_HASLA = "valkey-haslo"
TRYB_ACL = 0o640
DLUGOSC_HASLA_BAJTY = 24


def sciezka_hasla_administratora(korzen: Path, instancja: str) -> Path:
    return katalog_wspolny(korzen, KATALOG_INSTANCJI[instancja]) / "valkey-admin"


def sciezka_acl(korzen: Path, instancja: str) -> Path:
    return katalog_danych_wspolnych(korzen, KATALOG_INSTANCJI[instancja]) / "valkey" / "users.acl"


def _sciezka_hasla(rejestr: list[dict[str, Any]], korzen: Path, u: UzytkownikValkey) -> Path:
    sekret = znajdz(rejestr, u.srodowisko, u.skladnik, NAZWA_HASLA)
    if sekret is None:
        raise BladSekretu(f"{u.skladnik}: rejestr bez sekretu {NAZWA_HASLA}")
    return sekret.sciezka(korzen)


def _wlasciciel(u: UzytkownikValkey, rejestr: list[dict[str, Any]]) -> str:
    sekret = znajdz(rejestr, u.srodowisko, u.skladnik, NAZWA_HASLA)
    return sekret.wlasciciel if sekret else "root"


def zaloz_hasla(
    rejestr: list[dict[str, Any]],
    korzen: Path,
    instancja: str,
    wykonaj: bool,
    administrator: Path | None = None,
) -> list[Path]:
    """Zakłada brakujące hasła (48 znaków szesnastkowych); istniejących nie rusza.

    ``administrator`` wskazuje plik hasła administratora innej instancji (na przykład szyny zdarzeń).
    """
    cele = [
        (_sciezka_hasla(rejestr, korzen, u), _wlasciciel(u, rejestr))
        for u in uzytkownicy(rejestr, instancja)
    ]
    cele.append((administrator or sciezka_hasla_administratora(korzen, instancja), "root"))
    brakujace = [(sciezka, wlasciciel) for sciezka, wlasciciel in cele if not sciezka.exists()]
    if wykonaj:
        for sciezka, wlasciciel in brakujace:
            haslo = sprawdz_wartosc(sciezka.name, secrets.token_hex(DLUGOSC_HASLA_BAJTY))
            zapisz_sekret(sciezka, haslo, wlasciciel)
    return [sciezka for sciezka, _ in brakujace]


def renderuj(rejestr: list[dict[str, Any]], korzen: Path, instancja: str) -> str:
    """Treść `users.acl`; brak któregokolwiek pliku z hasłem kończy się błędem z listą braków."""
    sciezki = {u.nazwa: _sciezka_hasla(rejestr, korzen, u) for u in uzytkownicy(rejestr, instancja)}
    administrator = sciezka_hasla_administratora(korzen, instancja)
    brakujace = [s for s in (*sciezki.values(), administrator) if not s.is_file()]
    if brakujace:
        raise BladSekretu("brak plików z hasłami: " + ", ".join(str(s) for s in brakujace))

    def haslo(u: UzytkownikValkey) -> str:
        return sciezki[u.nazwa].read_text(encoding="utf-8").strip()

    return renderuj_acl(
        rejestr, instancja, haslo, administrator.read_text(encoding="utf-8").strip()
    )


def zapisz_acl(cel: Path, tekst: str, grupa: str | None) -> None:
    """Zapis atomowy z prawami 0640; grupa pozwala procesowi Valkey wczytać plik."""
    zapisz_atomowo(cel, tekst, TRYB_ACL)
    if grupa is not None:
        shutil.chown(cel, group=grupa)


def zaladuj(korzen: Path, instancja: str, gniazdo: str, administrator: Path | None = None) -> None:
    """`ACL LOAD` jako administrator instancji: nowe skróty działają bez restartu."""
    plik = administrator or sciezka_hasla_administratora(korzen, instancja)
    haslo = plik.read_text(encoding="utf-8").strip()
    (odpowiedz,) = jako_uzytkownik(gniazdo, UZYTKOWNIK_ADMINISTRATORA, haslo, [("ACL", "LOAD")])
    if odpowiedz != "OK":
        opis = odpowiedz.tekst if isinstance(odpowiedz, BladOdpowiedzi) else str(odpowiedz)
        raise BladSekretu(f"ACL LOAD odrzucony: {opis}")


def _polecenie_hasla(args: argparse.Namespace) -> int:
    for sciezka in zaloz_hasla(wczytaj_rejestr(), args.korzen, args.instancja, args.wykonaj):
        print(f"{'ZAŁOŻONO' if args.wykonaj else 'BRAK'} {sciezka}")
    return 0


def _polecenie_render(args: argparse.Namespace) -> int:
    tekst = renderuj(wczytaj_rejestr(), args.korzen, args.instancja)
    cel = args.wynik or sciezka_acl(args.korzen, args.instancja)
    if args.sprawdz:
        obecny = czytaj(cel) if cel.exists() else ""
        sys.stdout.writelines(roznica(obecny, tekst, str(cel), "render"))
        return 0 if obecny == tekst else 1
    zapisz_acl(cel, tekst, args.grupa)
    print(f"ZAPISANO {cel}")
    return 0


def _polecenie_kontroli(args: argparse.Namespace) -> int:
    plik = args.plik or sciezka_acl(args.korzen, args.instancja)
    problemy = kontrola_pliku(czytaj(plik), wczytaj_rejestr(), args.instancja)
    if args.gniazdo:
        problemy += kontrola_gniazda(args.gniazdo)
    for problem in problemy:
        print(f"BŁĄD {problem}")
    print("NIEZGODNE" if problemy else "OK")
    return 1 if problemy else 0


def _polecenie_zaladuj(args: argparse.Namespace) -> int:
    zaladuj(args.korzen, args.instancja, args.gniazdo)
    print("ACL LOAD wykonano")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Użytkownicy ACL instancji Valkey.")
    parser.add_argument("--korzen", type=Path, default=KORZEN_SRODOWISK, help=argparse.SUPPRESS)
    podpolecenia = parser.add_subparsers(dest="polecenie", required=True)
    for nazwa, funkcja in (
        ("hasla", _polecenie_hasla),
        ("render", _polecenie_render),
        ("kontrola", _polecenie_kontroli),
        ("zaladuj", _polecenie_zaladuj),
    ):
        p = podpolecenia.add_parser(nazwa)
        p.add_argument("instancja", choices=sorted(INSTANCJE))
        p.set_defaults(funkcja=funkcja)
        if nazwa == "hasla":
            p.add_argument("--wykonaj", action="store_true", help="bez tego tylko plan")
        if nazwa == "render":
            p.add_argument("-o", "--wynik", type=Path)
            p.add_argument("--sprawdz", action="store_true")
            p.add_argument("--grupa")
        if nazwa == "kontrola":
            p.add_argument("--plik", type=Path)
        if nazwa in ("kontrola", "zaladuj"):
            p.add_argument("--gniazdo", required=nazwa == "zaladuj")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return int(args.funkcja(args))
    except (BladSekretu, BladSzablonu, OSError, ConnectionError) as blad:
        print(f"BŁĄD {blad}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
