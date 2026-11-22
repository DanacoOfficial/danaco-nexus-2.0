# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Konta i grupy usług Nexusa z rejestru składników: plan, rozbieżności, polecenia, zastosowanie."""

from __future__ import annotations

import argparse
import grp
import os
import pwd
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from services.registry import KONTA_ZAJETE, PLIK_REJESTRU, wczytaj_rejestr

from .errors import BladBlokady, BladInstalacji

GRUPA_GNIAZD = {
    "produkcja": "danaco-nexus-sockets-production",
    "przedsionki": "danaco-nexus-sockets-staging",
    "ci": "danaco-nexus-sockets-ci",
}
# Środowisko składnika → klaster, z którego gniazd korzysta jego konto.
GRUPA_SRODOWISKA = {
    "produkcja": GRUPA_GNIAZD["produkcja"],
    "test": GRUPA_GNIAZD["przedsionki"],
    "przedsionek": GRUPA_GNIAZD["przedsionki"],
}
POWLOKA_BEZ_LOGOWANIA = "/usr/sbin/nologin"
KATALOG_DOMOWY = "/nonexistent"
DLUGOSC_NAZWY_KONTA = 32


@dataclass(frozen=True)
class Grupa:
    nazwa: str
    gid: int | None


@dataclass(frozen=True)
class Konto:
    nazwa: str
    uid: int
    grupy: tuple[str, ...]
    katalog_domowy: str = KATALOG_DOMOWY


@dataclass(frozen=True)
class PlanKont:
    grupy: tuple[Grupa, ...]
    konta: tuple[Konto, ...]


class StanSystemu:
    """Konta i grupy zapisane w systemie; testy podstawiają własną wersję."""

    def uid_konta(self, nazwa: str) -> int | None:
        try:
            return pwd.getpwnam(nazwa).pw_uid
        except KeyError:
            return None

    def konto_o_uid(self, uid: int) -> str | None:
        try:
            return pwd.getpwuid(uid).pw_name
        except KeyError:
            return None

    def gid_grupy(self, nazwa: str) -> int | None:
        try:
            return grp.getgrnam(nazwa).gr_gid
        except KeyError:
            return None

    def czlonkowie(self, nazwa: str) -> frozenset[str]:
        """Konta wymienione w grupie oraz konta z tą grupą jako główną."""
        try:
            grupa = grp.getgrnam(nazwa)
        except KeyError:
            return frozenset()
        glowni = {w.pw_name for w in pwd.getpwall() if w.pw_gid == grupa.gr_gid}
        return frozenset(grupa.gr_mem) | glowni


def zbuduj_plan(rejestr: list[dict[str, Any]]) -> PlanKont:
    """Konto na każde środowisko każdego składnika i trzy grupy dostępu do gniazd."""
    konta: list[Konto] = []
    for skladnik in rejestr:
        for srodowisko, dane in skladnik["srodowiska"].items():
            nazwa = dane["konto"]
            if nazwa in KONTA_ZAJETE or len(nazwa) > DLUGOSC_NAZWY_KONTA:
                raise BladBlokady(f"konto {nazwa}: zajęte przez obecny system albo za długie")
            grupy = (GRUPA_SRODOWISKA[srodowisko],) if dane.get("baza") else ()
            konta.append(Konto(nazwa, dane["uid"], grupy))
    if len({k.uid for k in konta}) != len(konta) or len({k.nazwa for k in konta}) != len(konta):
        raise BladBlokady("rejestr ma powtórzony UID albo nazwę konta")
    grupy_glowne = tuple(Grupa(k.nazwa, k.uid) for k in konta)
    grupy_gniazd = tuple(Grupa(n, None) for n in GRUPA_GNIAZD.values())
    return PlanKont(grupy_gniazd + grupy_glowne, tuple(konta))


def rozbieznosci_konta(konto: Konto, stan: StanSystemu) -> list[str]:
    problemy = []
    uid = stan.uid_konta(konto.nazwa)
    if uid is not None and uid != konto.uid:
        problemy.append(f"konto {konto.nazwa} ma UID {uid}, plan wymaga {konto.uid}")
    if uid is None and (inny := stan.konto_o_uid(konto.uid)) is not None:
        problemy.append(f"UID {konto.uid} zajęty przez konto {inny}")
    gid = stan.gid_grupy(konto.nazwa)
    if gid is not None and gid != konto.uid:
        problemy.append(f"grupa {konto.nazwa} ma GID {gid}, plan wymaga {konto.uid}")
    return problemy


def rozbieznosci(plan: PlanKont, stan: StanSystemu | None = None) -> list[str]:
    """Konflikty planu z systemem; z nimi `zastosuj` niczego nie zmienia."""
    stan = stan or StanSystemu()
    problemy = [p for konto in plan.konta for p in rozbieznosci_konta(konto, stan)]
    for grupa in GRUPA_GNIAZD.values():
        oczekiwani = {k.nazwa for k in plan.konta if grupa in k.grupy}
        obcy = stan.czlonkowie(grupa) - oczekiwani
        if grupa != GRUPA_GNIAZD["ci"] and obcy:
            problemy.append(f"grupa {grupa} ma obcych członków: {', '.join(sorted(obcy))}")
    return problemy


def polecenia(plan: PlanKont, stan: StanSystemu | None = None) -> list[list[str]]:
    """Polecenia dopełniające system do planu; puste, gdy wszystko już stoi."""
    stan = stan or StanSystemu()
    wynik: list[list[str]] = []
    for grupa in plan.grupy:
        if stan.gid_grupy(grupa.nazwa) is None:
            numer = ["--gid", str(grupa.gid)] if grupa.gid is not None else ["--system"]
            wynik.append(["groupadd", *numer, grupa.nazwa])
    for konto in plan.konta:
        if stan.uid_konta(konto.nazwa) is None:
            wynik.append(_polecenie_dodania(konto))
            continue
        brakujace = [g for g in konto.grupy if konto.nazwa not in stan.czlonkowie(g)]
        if brakujace:
            wynik.append(["usermod", "--append", "--groups", ",".join(brakujace), konto.nazwa])
    return wynik


def _polecenie_dodania(konto: Konto) -> list[str]:
    polecenie = ["useradd", "--system", "--uid", str(konto.uid), "--gid", konto.nazwa]
    polecenie += [
        "--no-create-home",
        "--home-dir",
        konto.katalog_domowy,
        "--shell",
        POWLOKA_BEZ_LOGOWANIA,
    ]
    if konto.grupy:
        polecenie += ["--groups", ",".join(konto.grupy)]
    return [*polecenie, konto.nazwa]


def zastosuj(
    plan: PlanKont,
    stan: StanSystemu | None = None,
    sprawdz: Callable[[PlanKont, StanSystemu], list[str]] = rozbieznosci,
) -> list[list[str]]:
    """Wykonuje `polecenia` jako root; konflikty planu z systemem przerywają przed zmianą."""
    stan = stan or StanSystemu()
    problemy = sprawdz(plan, stan)
    if problemy:
        raise BladInstalacji("konta: " + "; ".join(problemy))
    if os.geteuid() != 0:
        raise BladInstalacji("konta: zmiana kont wymaga uprawnień roota")
    wykonane = polecenia(plan, stan)
    for polecenie in wykonane:
        subprocess.run(polecenie, check=True)  # noqa: S603
    return wykonane


def _polecenie_konta(argumenty: argparse.Namespace) -> int:
    plan = zbuduj_plan(wczytaj_rejestr(argumenty.rejestr))
    if argumenty.wykonaj:
        lista_polecen = zastosuj(plan)
    else:
        problemy = rozbieznosci(plan)
        if problemy:
            raise BladInstalacji("konta: " + "; ".join(problemy))
        lista_polecen = polecenia(plan)
    for polecenie in lista_polecen:
        print(" ".join(polecenie))
    stan = "wykonano" if argumenty.wykonaj else "do wykonania (bez --wykonaj nic nie zmieniono)"
    print(f"konta: {len(lista_polecen)} poleceń {stan}")
    return 0


def dodaj_polecenie(podpolecenia: Any) -> None:
    parser = podpolecenia.add_parser("konta", help="konta i grupy usług z rejestru składników")
    parser.add_argument("--rejestr", type=Path, default=PLIK_REJESTRU)
    parser.add_argument("--wykonaj", action="store_true", help="wykonaj polecenia (root)")
    parser.set_defaults(funkcja=_polecenie_konta)
