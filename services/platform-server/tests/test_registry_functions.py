# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/tests/test_registry_functions.py
# Responsibility:   Implements test_registry_functions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Funkcje modułu rejestru: wczytywanie, zapis pamięci i limity przedsionków."""

from __future__ import annotations

from pathlib import Path

import pytest

from platform_server.errors import BladSzablonu
from platform_server.registry import bajty, limity_przedsionkow, wczytaj_rejestr

GIB = 1024**3


@pytest.mark.parametrize(
    ("zawartosc", "komunikat"),
    [("{niepoprawny", "niepoprawny JSON"), ('{"id": 1}', "listy składników"), ("[1, 2]", "listy")],
)
def test_wczytaj_rejestr_odrzuca_bledny_plik(
    tmp_path: Path, zawartosc: str, komunikat: str
) -> None:
    plik = tmp_path / "components.json"
    plik.write_text(zawartosc, encoding="utf-8")
    with pytest.raises(BladSzablonu, match=komunikat):
        wczytaj_rejestr(plik)


def test_wczytaj_rejestr_czyta_liste_wpisow(tmp_path: Path) -> None:
    plik = tmp_path / "components.json"
    plik.write_text('[{"id": "a"}]', encoding="utf-8")
    assert wczytaj_rejestr(plik) == [{"id": "a"}]


@pytest.mark.parametrize(
    ("zapis", "oczekiwane"),
    [("512M", 512 * 1024**2), ("2G", 2 * GIB), ("64K", 64 * 1024), ("40%", 50 * GIB)],
)
def test_bajty_zamienia_zapis_pamieci(zapis: str, oczekiwane: int) -> None:
    assert bajty(zapis, 125 * GIB) == oczekiwane


@pytest.mark.parametrize("zapis", ["", "2", "2GB", "g2", "1.5G", "-1G"])
def test_bajty_odrzuca_nieznany_zapis(zapis: str) -> None:
    with pytest.raises(BladSzablonu, match="nieznany zapis pamięci"):
        bajty(zapis, GIB)


def test_limity_przedsionkow_to_polowa_produkcji() -> None:
    produkcja = {
        "MemoryHigh": "1G",
        "MemoryMax": "3G",
        "TasksMax": 512,
        "CPUWeight": 100,
        "MemorySwapMax": "0",
        "OOMPolicy": "continue",
    }
    assert limity_przedsionkow(produkcja) == {
        "MemoryHigh": "512M",
        "MemoryMax": "1536M",
        "TasksMax": 256,
        "CPUWeight": 100,
        "MemorySwapMax": "0",
        "OOMPolicy": "continue",
    }


def test_limity_przedsionkow_dla_procentow_i_malych_wartosci() -> None:
    produkcja = {
        "MemoryHigh": "32%",
        "MemoryMax": "40%",
        "TasksMax": 1,
        "CPUWeight": 50,
        "MemorySwapMax": "0",
        "OOMPolicy": "continue",
    }
    wynik = limity_przedsionkow(produkcja)
    assert (wynik["MemoryHigh"], wynik["MemoryMax"], wynik["TasksMax"]) == ("16%", "20%", 1)


def test_limity_przedsionkow_zachowuja_nieparzyste_kilobajty() -> None:
    produkcja = {
        "MemoryHigh": "3K",
        "MemoryMax": "5K",
        "TasksMax": 3,
        "CPUWeight": 1,
        "MemorySwapMax": "0",
        "OOMPolicy": "continue",
    }
    wynik = limity_przedsionkow(produkcja)
    assert (wynik["MemoryHigh"], wynik["MemoryMax"], wynik["TasksMax"]) == ("1K", "2K", 1)


def test_limity_przedsionkow_rejestru_nie_przekraczaja_polowy_produkcji() -> None:
    ram = 125 * GIB
    for skladnik in wczytaj_rejestr():
        for jednostka in skladnik["jednostki"]:
            produkcja = jednostka["limity"]
            przedsionek = limity_przedsionkow(produkcja)
            for klucz in ("MemoryHigh", "MemoryMax"):
                assert 2 * bajty(przedsionek[klucz], ram) <= bajty(produkcja[klucz], ram)
            assert 2 * przedsionek["TasksMax"] <= max(produkcja["TasksMax"], 2)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
