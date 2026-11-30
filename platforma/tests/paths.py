# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Ścieżki i wartości wspólne testów rejestru i rendererów."""

from __future__ import annotations

from functools import cache
from pathlib import Path

from services.units import renderuj_katalog
from services.values import wczytaj_wartosci

KORZEN = Path(__file__).resolve().parents[1]
WARTOSCI_SERWERA = KORZEN / "apps" / "server"
SZABLONY = KORZEN / "apps" / "services" / "templates"
# Katalog szablonów jednostek `@NAZWA@` → plik wartości, z którego renderuje je instalator.
WARTOSCI_JEDNOSTEK = {
    "ecosystem-units": "values-units-staging.env",
    "indeks-python": "values-indeks-python.env",
    "postgres-ci": "values-postgres-ci.env",
    "postgres-production": "values-postgres-production.env",
    "postgres-staging": "values-postgres-staging.env",
    "powiadom": "values-units-staging.env",
}


def wartosci_katalogu(katalog: str) -> dict[str, str]:
    return wczytaj_wartosci(WARTOSCI_SERWERA / WARTOSCI_JEDNOSTEK[katalog])


@cache
def jednostki_2_0() -> dict[str, str]:
    """Wszystkie jednostki Nexusa 2.0 wyrenderowane z szablonów i wartości, bez nagłówka."""
    wynik: dict[str, str] = {}
    for katalog in WARTOSCI_JEDNOSTEK:
        wynik |= renderuj_katalog(SZABLONY / katalog, wartosci_katalogu(katalog), None)
    return wynik


def wiersze(nazwa: str) -> list[str]:
    return jednostki_2_0()[nazwa].splitlines()


def zapis(jednostka: str) -> set[str]:
    """Ścieżki ze wszystkich wierszy ReadWritePaths= jednostki."""
    return {
        sciezka
        for wiersz in jednostka.splitlines()
        if wiersz.startswith("ReadWritePaths=")
        for sciezka in wiersz.removeprefix("ReadWritePaths=").split()
    }
