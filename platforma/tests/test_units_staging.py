# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rozdzielenie klastrów PostgreSQL produkcji i przedsionków: porty, gniazda, dane i konta."""

from __future__ import annotations

import pytest

from paths import jednostki_2_0, wiersze, zapis

PRODUKCJA = "danaco-nexus-2-postgres-production.service"
PRZEDSIONKI = "danaco-nexus-2-postgres-staging.service"
CI = "danaco-nexus-2-postgres-ci.service"
KLASTRY = (PRODUKCJA, PRZEDSIONKI, CI)


def _wartosc(nazwa: str, klucz: str) -> str:
    (wiersz,) = [w for w in wiersze(nazwa) if w.startswith(f"{klucz}=")]
    return wiersz.removeprefix(f"{klucz}=")


@pytest.mark.parametrize("nazwa", KLASTRY)
def test_klaster_ma_jeden_katalog_gniazd_i_nie_slucha_na_tcp(nazwa: str) -> None:
    jednostka = jednostki_2_0()[nazwa]
    assert jednostka.count("unix_socket_directories=") == 1
    assert "listen_addresses= " in jednostka


def test_klastry_nie_dziela_portu_gniazda_ani_danych() -> None:
    teksty = {nazwa: jednostki_2_0()[nazwa] for nazwa in KLASTRY}
    porty = {nazwa: tekst.split("-c port=")[1].split()[0] for nazwa, tekst in teksty.items()}
    assert len(set(porty.values())) == len(KLASTRY), porty
    katalogi = [zapis(tekst) for tekst in teksty.values()]
    for numer, pierwszy in enumerate(katalogi):
        for drugi in katalogi[numer + 1 :]:
            assert not pierwszy & drugi


def test_klaster_produkcji_nie_siega_do_danych_przedsionkow() -> None:
    assert "przedsionek" not in jednostki_2_0()[PRODUKCJA]
    assert "/staging" not in jednostki_2_0()[PRODUKCJA]
    assert "/production" not in jednostki_2_0()[PRZEDSIONKI]
