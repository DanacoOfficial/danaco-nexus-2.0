# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/secrets_manifest.py
# Responsibility:   Implements secrets_manifest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Manifest nazw sekretów: które pliki leżą w katalogu `secrets/` składnika i kto je czyta.

Źródłem nazw jest pole `sekrety` wpisów rejestru `components.json`; tu dochodzą tylko właściciele
plików i okresy rotacji. Korzenie katalogów pochodzą ze zmiennych środowiska
`DANACO_NEXUS_2_ENVIRONMENTS_DIR`
(dane środowisk), `DANACO_NEXUS_2_SECRETS_DIR` (sekrety) i `DANACO_NEXUS_2_SOCKETS_DIR` (gniazda
uniksowe).
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .registry import SRODOWISKA

# Usługi wspólne środowisk (PostgreSQL, Qdrant, Valkey) trzymają dane w
# <środowiska>/<staging|production>/nexus-home/data.
KORZEN_SRODOWISK = Path(os.environ.get("DANACO_NEXUS_2_ENVIRONMENTS_DIR", "environments"))
#: Stała wskazuje element, do którego należą usługi wspólne środowiska.
ELEMENT_USLUG_WSPOLNYCH = "nexus-home"
ETAP_SRODOWISKA = {"production": "production", "staging": "staging", "test": "test"}
# Sekrety leżą poza katalogiem danych: ten sam układ katalogów, inny korzeń.
KORZEN_SEKRETOW = Path(os.environ.get("DANACO_NEXUS_2_SECRETS_DIR", "secrets"))
#: Stała wskazuje katalog gniazd uniksowych klastrów PostgreSQL, Valkey i szyny zdarzeń.
KATALOG_GNIAZD = os.environ.get("DANACO_NEXUS_2_SOCKETS_DIR", "sockets")
# Słownik mapuje identyfikator środowiska w rejestrze na katalog środowiska.
KATALOG_SRODOWISKA = {"produkcja": "production", "test": "test", "przedsionek": "staging"}
KATALOG_SEKRETOW = "secrets"
WLASCICIEL_DOMYSLNY = "root"
OKRES_VALKEY_DNI = 180
OKRES_KLUCZA_USLUGI_DNI = 365
OKRES_QDRANT_DNI = 90
OKRES_STRIPE_DNI = 365
NAZWY_STRIPE = frozenset({"stripe-secret-key", "stripe-webhook-secret"})
_KLUCZ_USLUGI = re.compile(r"klucz(-[a-z]+)?-uslugi\.pem")
POPRZEDNI = "-previous"


@dataclass(frozen=True)
class Sekret:
    srodowisko: str
    skladnik: str
    nazwa: str
    wlasciciel: str
    okres_dni: int | None

    def katalog(self, korzen: Path = KORZEN_SRODOWISK) -> Path:
        return katalog_sekretow(korzen, self.srodowisko, self.skladnik)

    def sciezka(self, korzen: Path = KORZEN_SRODOWISK) -> Path:
        return self.katalog(korzen) / self.nazwa


def korzen_sekretow(korzen: Path) -> Path:
    """Korzeń środowisk kieruje sekrety do `KORZEN_SEKRETOW`; korzeń podany wprost obejmuje oba."""
    return KORZEN_SEKRETOW if korzen == KORZEN_SRODOWISK else korzen


def katalog_sekretow(korzen: Path, srodowisko: str, skladnik: str) -> Path:
    return korzen_sekretow(korzen) / KATALOG_SRODOWISKA[srodowisko] / skladnik / KATALOG_SEKRETOW


def katalog_danych_wspolnych(korzen: Path, instancja: str) -> Path:
    """Funkcja zwraca ścieżkę danych usług wspólnych środowiska `instancja` (production, staging,
    test)."""
    return korzen / ETAP_SRODOWISKA[instancja] / ELEMENT_USLUG_WSPOLNYCH / "data"


def katalog_wspolny(korzen: Path, instancja: str) -> Path:
    return korzen_sekretow(korzen) / instancja / "shared" / KATALOG_SEKRETOW


def okres_rotacji(nazwa: str) -> int | None:
    """Okres rotacji w dniach albo None, gdy dla nazwy nie ustalono okresu."""
    if nazwa == "valkey-haslo":
        return OKRES_VALKEY_DNI
    if _KLUCZ_USLUGI.fullmatch(nazwa):
        return OKRES_KLUCZA_USLUGI_DNI
    if nazwa == "qdrant-token":
        return OKRES_QDRANT_DNI
    if nazwa in NAZWY_STRIPE:
        return OKRES_STRIPE_DNI
    return None


def wlasciciel_pliku(nazwa: str) -> str:
    return WLASCICIEL_DOMYSLNY


def klucz_uslugi(nazwa: str) -> bool:
    """Czy nazwa to klucz prywatny klienta usługi (`private_key_jwt`)."""
    return bool(_KLUCZ_USLUGI.fullmatch(nazwa))


def manifest(
    rejestr: Iterable[dict[str, Any]], srodowiska: Iterable[str] = SRODOWISKA
) -> Iterator[Sekret]:
    """Funkcja zwraca wszystkie sekrety rejestru w kolejności składników, środowisk i nazw."""
    srodowiska = tuple(srodowiska)
    for skladnik in rejestr:
        for srodowisko in srodowiska:
            for nazwa in skladnik["sekrety"]:
                yield Sekret(
                    srodowisko,
                    skladnik["id_kodu"],
                    nazwa,
                    wlasciciel_pliku(nazwa),
                    okres_rotacji(nazwa),
                )


def znajdz(
    rejestr: Iterable[dict[str, Any]], srodowisko: str, skladnik: str, nazwa: str
) -> Sekret | None:
    for sekret in manifest(rejestr, (srodowisko,)):
        if sekret.skladnik == skladnik and sekret.nazwa == nazwa:
            return sekret
    return None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
