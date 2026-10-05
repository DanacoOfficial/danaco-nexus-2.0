"""Podpolecenie `environments` instalatora (`python -m server.install environments`)."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any

from .environments_layout import DIRECTORIES, apply_layout, write_docs
from .errors import BladInstalacji
from .pipeline.registry_layout import PROJECT_ROOT


def _command(arguments: argparse.Namespace) -> int:
    if not arguments.wykonaj:
        for directory in DIRECTORIES:
            print(
                f"{arguments.korzen / directory.path} {directory.owner}:{directory.group} "
                f"{directory.mode:04o}"
            )
        print("środowiska: bez --wykonaj nic nie zmieniono")
        return 0
    if os.geteuid() != 0:
        raise BladInstalacji("środowiska: zmiana właściciela katalogów wymaga uprawnień roota")
    for path in apply_layout(arguments.korzen):
        print(f"katalog {arguments.korzen / path}")
    for path in write_docs(arguments.korzen):
        print(f"zapisano {arguments.korzen / path}")
    print("środowiska: katalogi i opisy zastosowane")
    return 0


def dodaj_polecenie(podpolecenia: Any) -> None:
    parser = podpolecenia.add_parser("environments", help="katalogi środowisk i ich opisy")
    parser.add_argument("--korzen", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--wykonaj", action="store_true", help="zastosuj zmiany (root)")
    parser.set_defaults(funkcja=_command)
