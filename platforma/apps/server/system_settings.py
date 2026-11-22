# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Pliki ustawień systemu: katalogi gniazd (tmpfiles.d) i parametry jądra (sysctl)."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path
from typing import Any

from services.files import czytaj, zapisz_atomowo
from services.registry import PLIK_REJESTRU, wczytaj_rejestr

from .accounts import GRUPA_GNIAZD
from .errors import BladBlokady

KATALOG_GNIAZD = "/run/danaco-nexus-sockets"
# Klaster z GRUPA_GNIAZD → podkatalog gniazd (nazwy katalogów według glossary-names.md).
PODKATALOG_KLASTRA = {"produkcja": "production", "przedsionki": "staging", "ci": "ci"}
PLIK_TMPFILES = "tmpfiles.d/danaco-nexus-sockets.conf"
PLIK_SYSCTL = "sysctl.d/90-danaco-nexus.conf"
# Konto klastra PostgreSQL testowego CI zakłada krok „Konta potoku, runnerów i rejestru pakietów, sudoers, sieć”.
WLASCICIEL_CI = "danaco-nexus-postgres-ci"
KONTO_USLUG_WSPOLNYCH = "platforma"
SYSCTL = """\
# Ustawienia jądra Danaco Nexus. Instaluje apps/server/install.py jako /etc/sysctl.d/90-danaco-nexus.conf
# (po plikach pakietów, np. /usr/lib/sysctl.d/55-ptrace.conf).
#
# ptrace tylko do własnych potomków: proces konta usług nie odczyta pamięci innego procesu tego
# samego konta ani nie podepnie się do niego debugerem. Wartość 2 zablokowałaby gdb, strace
# i rr bez uprawnień administratora, dlatego 1.
kernel.yama.ptrace_scope = 1
"""


def _konto_uslug_wspolnych(rejestr: list[dict[str, Any]], srodowisko: str) -> str:
    for skladnik in rejestr:
        if skladnik["id"] == KONTO_USLUG_WSPOLNYCH:
            return skladnik["srodowiska"][srodowisko]["konto"]
    raise BladBlokady(f"rejestr bez składnika {KONTO_USLUG_WSPOLNYCH}")


def renderuj_tmpfiles(rejestr: list[dict[str, Any]]) -> str:
    """Katalogi gniazd 0750: właściciel to konto klastra, grupa to grupa dostępu klastra.

    Właściciel musi móc tworzyć w katalogu gniazdo, dlatego nie jest nim root;
    dostęp klientów daje wyłącznie członkostwo w grupie dostępu.
    """
    wlasciciele = {
        "produkcja": _konto_uslug_wspolnych(rejestr, "produkcja"),
        "przedsionki": _konto_uslug_wspolnych(rejestr, "test"),
        "ci": WLASCICIEL_CI,
    }
    wiersze = [
        "# Katalogi gniazd PostgreSQL i Valkey. Plik z apps/server/system_settings.py (nie edytować ręcznie).",
        f"d {KATALOG_GNIAZD} 0755 root root -",
    ]
    wiersze += [
        f"d {KATALOG_GNIAZD}/{PODKATALOG_KLASTRA[klaster]} 0750 {wlasciciele[klaster]} {grupa} -"
        for klaster, grupa in GRUPA_GNIAZD.items()
    ]
    return "\n".join(wiersze) + "\n"


def zainstaluj(rejestr: list[dict[str, Any]], katalog_etc: Path) -> list[Path]:
    """Zapisuje pliki atomowo (0644); zwraca ścieżki plików, których treść się zmieniła."""
    zmienione = []
    for wzgledna, tresc in ((PLIK_TMPFILES, renderuj_tmpfiles(rejestr)), (PLIK_SYSCTL, SYSCTL)):
        cel = katalog_etc / wzgledna
        if cel.exists() and czytaj(cel) == tresc:
            continue
        zapisz_atomowo(cel, tresc, 0o644)
        zmienione.append(cel)
    return zmienione


def _aktywuj(katalog_etc: Path) -> None:
    tmpfiles = ["systemd-tmpfiles", "--create", str(katalog_etc / PLIK_TMPFILES)]
    sysctl = ["sysctl", "--load", str(katalog_etc / PLIK_SYSCTL)]
    for polecenie in (tmpfiles, sysctl):
        subprocess.run(polecenie, check=True)  # noqa: S603


def _polecenie_ustawienia(argumenty: argparse.Namespace) -> int:
    zmienione = zainstaluj(wczytaj_rejestr(argumenty.rejestr), argumenty.katalog_etc)
    for sciezka in zmienione:
        print(f"zapisano {sciezka}")
    print(f"ustawienia: zmieniono plików: {len(zmienione)}")
    if argumenty.aktywuj and zmienione:
        _aktywuj(argumenty.katalog_etc)
    return 0


def dodaj_polecenie(podpolecenia: Any) -> None:
    parser = podpolecenia.add_parser("ustawienia", help="tmpfiles.d gniazd i sysctl")
    parser.add_argument("--rejestr", type=Path, default=PLIK_REJESTRU)
    parser.add_argument("--katalog-etc", type=Path, default=Path("/etc"))
    parser.add_argument(
        "--aktywuj", action="store_true", help="po zapisie załaduj ustawienia (root)"
    )
    parser.set_defaults(funkcja=_polecenie_ustawienia)
