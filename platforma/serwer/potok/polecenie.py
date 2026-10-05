"""Polecenie `instaluj potok`: konta, sudoers i sieć runnerów jednym przebiegiem."""

from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path
from typing import Any

from .. import konta
from ..bledy import BladInstalacji
from . import konta_potoku, siec, sudoers

JEDNOSTKA_SIECI = "danaco-nexus-runnery-nft.service"


def _wymagaj_roota() -> None:
    if os.geteuid() != 0:
        raise BladInstalacji("potok: zapis do /etc i zmiana kont wymaga uprawnień roota")


def _uruchom(*polecenie: str) -> None:
    subprocess.run(polecenie, check=True)  # noqa: S603


def _aktywuj_siec() -> None:
    _uruchom("/usr/bin/systemctl", "daemon-reload")
    _uruchom("/usr/bin/systemctl", "enable", JEDNOSTKA_SIECI)
    _uruchom("/usr/bin/systemctl", "restart", JEDNOSTKA_SIECI)


def _wykonaj(opis: konta_potoku.KontaPotoku, katalog_etc: Path) -> None:
    _wymagaj_roota()
    for polecenie in konta.zastosuj(opis.plan, sprawdz=konta_potoku.rozbieznosci):
        print(" ".join(polecenie))
    if sudoers.zainstaluj(katalog_etc):
        print(f"zapisano {katalog_etc / sudoers.PLIK_SUDOERS}")
    for sciezka in siec.zainstaluj(opis.runnery, katalog_etc):
        print(f"zapisano {sciezka}")
    _aktywuj_siec()


def _polecenie_potok(argumenty: argparse.Namespace) -> int:
    opis = konta_potoku.zbuduj_konta_potoku()
    if argumenty.wykonaj:
        _wykonaj(opis, argumenty.katalog_etc)
        print("potok: konta, sudoers i sieć runnerów zastosowane")
        return 0
    problemy = konta_potoku.rozbieznosci(opis.plan)
    if problemy:
        raise BladInstalacji("potok: " + "; ".join(problemy))
    for polecenie in konta.polecenia(opis.plan):
        print(" ".join(polecenie))
    print("potok: bez --wykonaj nic nie zmieniono")
    return 0


def dodaj_polecenie(podpolecenia: Any) -> None:
    parser = podpolecenia.add_parser("potok", help="konta potoku, sudoers i sieć runnerów")
    parser.add_argument("--katalog-etc", type=Path, default=Path("/etc"))
    parser.add_argument("--wykonaj", action="store_true", help="zastosuj zmiany (root)")
    parser.set_defaults(funkcja=_polecenie_potok)
