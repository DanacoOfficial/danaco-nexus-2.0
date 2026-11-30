# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Blokada kanału: ograniczone oczekiwanie, zwalnianie i dziedziczenie."""

from __future__ import annotations

import threading
import time
from pathlib import Path

import pytest

from nexus_releases.errors import BladUzycia, BlokadaZajeta
from nexus_releases.lock import (
    CZEKANIE_DOMYSLNE_S,
    ZMIENNA_CZEKANIA,
    Blokada,
    czas_oczekiwania,
    pod_blokada,
)


def test_czas_oczekiwania_domyslny_i_ze_zmiennej() -> None:
    assert czas_oczekiwania({}) == CZEKANIE_DOMYSLNE_S == 900
    assert czas_oczekiwania({ZMIENNA_CZEKANIA: ""}) == CZEKANIE_DOMYSLNE_S
    assert czas_oczekiwania({ZMIENNA_CZEKANIA: "2.5"}) == 2.5


@pytest.mark.parametrize("wartosc", ["abc", "-1"])
def test_czas_oczekiwania_odrzuca_bledne_wartosci(wartosc: str) -> None:
    with pytest.raises(BladUzycia, match=ZMIENNA_CZEKANIA):
        czas_oczekiwania({ZMIENNA_CZEKANIA: wartosc})


def test_czas_oczekiwania_czyta_srodowisko_procesu(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ZMIENNA_CZEKANIA, "7")
    assert Blokada(Path("/nieistotna")).czekaj_s == 7


def test_zajeta_blokada_konczy_sie_po_limicie(tmp_path: Path) -> None:
    sciezka = tmp_path / "locks" / "staging" / "identity.lock"
    with Blokada(sciezka, czekaj_s=5) as pierwsza:
        assert pierwsza.trzymana
        start = time.monotonic()
        with pytest.raises(BlokadaZajeta, match="identity.lock"):
            Blokada(sciezka, czekaj_s=0.3).zajmij()
        assert 0.3 <= time.monotonic() - start < 3
    assert not pierwsza.trzymana
    with Blokada(sciezka, czekaj_s=0):
        pass


def test_oczekujacy_przejmuje_blokade_po_zwolnieniu(tmp_path: Path) -> None:
    sciezka = tmp_path / "k.lock"
    pierwsza = Blokada(sciezka, czekaj_s=5)
    pierwsza.zajmij()
    zwolnienie = threading.Timer(0.3, pierwsza.zwolnij)
    zwolnienie.start()
    with Blokada(sciezka, czekaj_s=5) as druga:
        assert druga.trzymana
    zwolnienie.join()


def test_ponowne_zajecie_tego_samego_obiektu_to_blad_uzycia(tmp_path: Path) -> None:
    with Blokada(tmp_path / "k.lock", czekaj_s=0) as blokada, pytest.raises(BladUzycia):
        blokada.zajmij()


def test_pod_blokada_bez_dziedziczenia_zajmuje_i_zwalnia(tmp_path: Path) -> None:
    sciezka = tmp_path / "k.lock"
    with pod_blokada(sciezka, 0) as blokada:
        assert blokada.trzymana
    assert not blokada.trzymana


def test_pod_blokada_dziedziczy_trzymana_zamiast_brac_drugiej(tmp_path: Path) -> None:
    sciezka = tmp_path / "k.lock"
    with Blokada(sciezka, czekaj_s=0) as promocja:
        with pod_blokada(sciezka, 0, dziedziczona=promocja) as cofniecie:
            assert cofniecie is promocja
        # Dziedziczący nie zwalnia cudzej blokady.
        assert promocja.trzymana


def test_pod_blokada_odrzuca_cudza_albo_zwolniona_blokade(tmp_path: Path) -> None:
    inna = Blokada(tmp_path / "inna.lock", czekaj_s=0)
    with pytest.raises(BladUzycia), pod_blokada(tmp_path / "k.lock", 0, dziedziczona=inna):
        pass
    with inna, pytest.raises(BladUzycia), pod_blokada(tmp_path / "k.lock", 0, dziedziczona=inna):
        pass
