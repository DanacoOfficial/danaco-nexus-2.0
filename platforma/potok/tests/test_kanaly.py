"""Promocje i cofnięcia kanału na magazynie próbnym (scenariusze ze skryptów wydań)."""

from __future__ import annotations

import pytest

from conftest import WERSJE as Z
from nexus_wydania.bledy import BladUzycia, BlokadaZajeta, BrakWersji
from nexus_wydania.blokada import Blokada
from nexus_wydania.kanaly import biezaca_wersja, cofnij, poprzednie_wersje, przestaw_kanal
from nexus_wydania.magazyn import Magazyn


def numerowane(magazyn: Magazyn, kanal: str) -> dict[str, str]:
    katalog = magazyn.katalog_poprzednich(kanal)
    return {
        wpis.name: wpis.resolve().name
        for wpis in sorted(katalog.glob("[0-9]*"))
        if wpis.is_symlink()
    }


def test_siedem_promocji_zostawia_piec_poprzednich(magazyn: Magazyn) -> None:
    for wersja in Z[:7]:
        przestaw_kanal(magazyn, "wewnetrzna", wersja, czekaj_s=0)
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[6]
    # Pierwsza promowana (Z[0]) wypadła jako szósta.
    assert numerowane(magazyn, "wewnetrzna") == {
        "1": Z[5],
        "2": Z[4],
        "3": Z[3],
        "4": Z[2],
        "5": Z[1],
    }
    # Dowiązania bezwzględne do katalogów wersji; nic nie jest kopiowane.
    kanal = magazyn.kanal("wewnetrzna")
    assert kanal.resolve() == (magazyn.wersje / Z[6]).resolve()


def test_przestawienie_zwraca_poprzednia_i_jest_idempotentne(magazyn: Magazyn) -> None:
    assert przestaw_kanal(magazyn, "przedsionek", Z[0], czekaj_s=0) is None
    assert przestaw_kanal(magazyn, "przedsionek", Z[1], czekaj_s=0) == Z[0]
    assert przestaw_kanal(magazyn, "przedsionek", Z[1], czekaj_s=0) == Z[1]
    assert poprzednie_wersje(magazyn, "przedsionek") == [Z[0]]


def test_kanaly_skladnika_maja_osobne_listy_poprzednich(magazyn: Magazyn) -> None:
    przestaw_kanal(magazyn, "przedsionek", Z[0], czekaj_s=0)
    przestaw_kanal(magazyn, "przedsionek", Z[1], czekaj_s=0)
    przestaw_kanal(magazyn, "wewnetrzna", Z[0], czekaj_s=0)
    assert poprzednie_wersje(magazyn, "wewnetrzna") == []
    assert poprzednie_wersje(magazyn, "przedsionek") == [Z[0]]


def test_ponowna_promocja_starszej_wersji_usuwa_ja_z_listy(magazyn: Magazyn) -> None:
    for wersja in (Z[0], Z[1], Z[2], Z[0]):
        przestaw_kanal(magazyn, "wewnetrzna", wersja, czekaj_s=0)
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[0]
    assert poprzednie_wersje(magazyn, "wewnetrzna") == [Z[2], Z[1]]


def test_cofniecia_przesuwaja_liste_i_nie_wracaja_do_zepsutej(magazyn: Magazyn) -> None:
    for wersja in Z[:7]:
        przestaw_kanal(magazyn, "wewnetrzna", wersja, czekaj_s=0)

    assert cofnij(magazyn, "wewnetrzna", 1, czekaj_s=0) == (Z[6], Z[5])
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[5]
    assert numerowane(magazyn, "wewnetrzna") == {"1": Z[4], "2": Z[3], "3": Z[2], "4": Z[1]}

    # Cel to poprzednie/2 (Z[3]); przeskoczona Z[4] i wycofana Z[5] wypadają z listy.
    cofnij(magazyn, "wewnetrzna", 2, czekaj_s=0)
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[3]
    assert numerowane(magazyn, "wewnetrzna") == {"1": Z[2], "2": Z[1]}

    # Numer spoza listy nic nie zmienia.
    with pytest.raises(BrakWersji, match="nr 3"):
        cofnij(magazyn, "wewnetrzna", 3, czekaj_s=0)
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[3]

    # Promocja wskazanej wersji dopisuje wycofaną na początek listy.
    przestaw_kanal(magazyn, "wewnetrzna", Z[7], czekaj_s=0)
    assert numerowane(magazyn, "wewnetrzna") == {"1": Z[3], "2": Z[2], "3": Z[1]}


@pytest.mark.parametrize("numer", [0, 6, -1])
def test_numer_poprzedniej_poza_zakresem(magazyn: Magazyn, numer: int) -> None:
    with pytest.raises(BladUzycia):
        cofnij(magazyn, "wewnetrzna", numer, czekaj_s=0)


def test_cofniecie_bez_zapisanych_poprzednich(magazyn: Magazyn) -> None:
    przestaw_kanal(magazyn, "wewnetrzna", Z[0], czekaj_s=0)
    with pytest.raises(BrakWersji):
        cofnij(magazyn, "wewnetrzna", 1, czekaj_s=0)
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[0]


def test_cofniecie_do_usunietej_wersji_nic_nie_zmienia(magazyn: Magazyn) -> None:
    for wersja in Z[:3]:
        przestaw_kanal(magazyn, "wewnetrzna", wersja, czekaj_s=0)
    (magazyn.wersje / Z[1] / "pliki").rmdir()
    (magazyn.wersje / Z[1]).rmdir()
    with pytest.raises(BrakWersji):
        cofnij(magazyn, "wewnetrzna", 1, czekaj_s=0)
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[2]


def test_przestawienie_nieistniejacej_wersji_i_nieznanego_kanalu(magazyn: Magazyn) -> None:
    with pytest.raises(BrakWersji):
        przestaw_kanal(magazyn, "wewnetrzna", "20300101-000000-deadbeef", czekaj_s=0)
    with pytest.raises(BladUzycia):
        przestaw_kanal(magazyn, "test", Z[0], czekaj_s=0)
    assert biezaca_wersja(magazyn, "wewnetrzna") is None


def test_zajeta_blokada_odmawia_i_zostawia_kanal_bez_zmian(magazyn: Magazyn) -> None:
    przestaw_kanal(magazyn, "wewnetrzna", Z[0], czekaj_s=0)
    # Blokada składnika jest wspólna dla obu kanałów: trzyma ją przestawienie `przedsionek`.
    with Blokada(magazyn.sciezka_blokady("przedsionek"), czekaj_s=0):
        with pytest.raises(BlokadaZajeta):
            przestaw_kanal(magazyn, "wewnetrzna", Z[1], czekaj_s=0.2)
        with pytest.raises(BlokadaZajeta):
            cofnij(magazyn, "wewnetrzna", 1, czekaj_s=0.2)
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[0]


def test_cofniecie_automatyczne_dziedziczy_blokade_promocji(magazyn: Magazyn) -> None:
    przestaw_kanal(magazyn, "wewnetrzna", Z[0], czekaj_s=0)
    sciezka = magazyn.sciezka_blokady("wewnetrzna")
    with Blokada(sciezka, czekaj_s=0) as promocja:
        przestaw_kanal(magazyn, "wewnetrzna", Z[1], blokada=promocja, czekaj_s=0)
        # Test dymny nie przeszedł: cofnięcie w tym samym przebiegu, bez zakleszczenia.
        assert cofnij(magazyn, "wewnetrzna", 1, blokada=promocja, czekaj_s=0) == (Z[1], Z[0])
        assert promocja.trzymana
        # Cały czas nikt inny nie wejdzie.
        with pytest.raises(BlokadaZajeta):
            Blokada(sciezka, czekaj_s=0.1).zajmij()
    assert biezaca_wersja(magazyn, "wewnetrzna") == Z[0]
