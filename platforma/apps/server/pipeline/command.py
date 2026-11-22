# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Podpolecenia `potok` i `registry` instalatora (`python -m server.install`): konta, sudoers, sieć runnerów, katalogi rejestru i skrzynka przyjęć."""

from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path
from typing import Any

from .. import accounts
from ..errors import BladInstalacji
from . import network, pipeline_accounts, registry_layout, registry_units, sudoers, tool_install

JEDNOSTKA_SIECI = "danaco-nexus-2-runners-nft.service"


def _wymagaj_roota() -> None:
    if os.geteuid() != 0:
        raise BladInstalacji("potok: zapis do /etc i zmiana kont wymaga uprawnień roota")


def _uruchom(*polecenie: str) -> None:
    subprocess.run(polecenie, check=True)  # noqa: S603


def _aktywuj_siec() -> None:
    _uruchom("/usr/bin/systemctl", "daemon-reload")
    _uruchom("/usr/bin/systemctl", "enable", JEDNOSTKA_SIECI)
    _uruchom("/usr/bin/systemctl", "restart", JEDNOSTKA_SIECI)


def _wykonaj(opis: pipeline_accounts.KontaPotoku, katalog_etc: Path) -> None:
    _wymagaj_roota()
    for polecenie in accounts.zastosuj(opis.plan, sprawdz=pipeline_accounts.rozbieznosci):
        print(" ".join(polecenie))
    if sudoers.zainstaluj(katalog_etc):
        print(f"zapisano {katalog_etc / sudoers.PLIK_SUDOERS}")
    for sciezka in network.zainstaluj(opis.runnery, katalog_etc):
        print(f"zapisano {sciezka}")
    _aktywuj_siec()


def _polecenie_potok(argumenty: argparse.Namespace) -> int:
    opis = pipeline_accounts.zbuduj_konta_potoku()
    if argumenty.wykonaj:
        _wykonaj(opis, argumenty.katalog_etc)
        print("potok: konta, sudoers i sieć runnerów zastosowane")
        return 0
    problemy = pipeline_accounts.rozbieznosci(opis.plan)
    if problemy:
        raise BladInstalacji("potok: " + "; ".join(problemy))
    for polecenie in accounts.polecenia(opis.plan):
        print(" ".join(polecenie))
    print("potok: bez --wykonaj nic nie zmieniono")
    return 0


def _activate_registry_units() -> None:
    _uruchom("/usr/bin/systemctl", "daemon-reload")
    _uruchom("/usr/bin/systemctl", "enable", "--now", *registry_units.ENABLED_UNITS)


def _execute_registry(etc_dir: Path, root: Path) -> None:
    _wymagaj_roota()
    for path in registry_layout.apply_directories(root):
        print(f"katalog {root / path}")
    for path in registry_layout.write_docs(root):
        print(f"zapisano {root / path}")
    for path in registry_layout.link_versions(root):
        print(f"dowiązanie {root / path}")
    if registry_layout.create_events_log(root):
        print(f"dziennik {root / registry_layout.EVENTS_FILE}")
    for path in registry_units.install(etc_dir):
        print(f"zapisano {path}")
    _activate_registry_units()


def _registry_command(arguments: argparse.Namespace) -> int:
    if arguments.wykonaj:
        _execute_registry(arguments.katalog_etc, arguments.korzen)
        print("rejestr: katalogi, dziennik i jednostki skrzynki przyjęć zastosowane")
        return 0
    for directory in registry_layout.DIRECTORIES:
        print(
            f"{arguments.korzen / directory.path} {directory.owner}:{directory.group} "
            f"{directory.mode:04o}"
        )
    for name in registry_units.units():
        print(f"jednostka {name}")
    print("rejestr: bez --wykonaj nic nie zmieniono")
    return 0


def _tool_command(arguments: argparse.Namespace) -> int:
    if not arguments.wykonaj:
        print(f"środowisko {tool_install.VENV_DIRECTORY} z koła repozytorium")
        print(f"wywołanie {tool_install.LAUNCHER}")
        print(f"nakładka {tool_install.SEAL_OVERLAY}")
        print(f"klucz publiczny {tool_install.PUBLIC_KEY_TARGET}")
        print("narzędzie: bez --wykonaj nic nie zmieniono")
        return 0
    _wymagaj_roota()
    for path in tool_install.install():
        print(f"zapisano {path}")
    print("narzędzie: nexus-releases i nakładka utwardzająca zainstalowane")
    return 0


def dodaj_polecenie(podpolecenia: Any) -> None:
    parser = podpolecenia.add_parser("potok", help="konta potoku, sudoers i sieć runnerów")
    parser.add_argument("--katalog-etc", type=Path, default=Path("/etc"))
    parser.add_argument("--wykonaj", action="store_true", help="zastosuj zmiany (root)")
    parser.set_defaults(funkcja=_polecenie_potok)
    registry = podpolecenia.add_parser("registry", help="katalogi rejestru i skrzynka przyjęć")
    registry.add_argument("--katalog-etc", type=Path, default=Path("/etc"))
    registry.add_argument("--korzen", type=Path, default=registry_layout.PROJECT_ROOT)
    registry.add_argument("--wykonaj", action="store_true", help="zastosuj zmiany (root)")
    registry.set_defaults(funkcja=_registry_command)
    tool = podpolecenia.add_parser("tool", help="nexus-releases i nakładka utwardzająca wersje")
    tool.add_argument("--wykonaj", action="store_true", help="zastosuj zmiany (root)")
    tool.set_defaults(funkcja=_tool_command)
