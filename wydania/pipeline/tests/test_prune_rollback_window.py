# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Sprzątanie z ochroną okna cofnięcia: zamki wersji ekosystemu z kanałów i ich poprzednich."""

from __future__ import annotations

import json

import pytest

from conftest import WERSJE as Z
from nexus_releases.channels import przestaw_kanal
from nexus_releases.cli import main
from nexus_releases.errors import BladIntegralnosci, BlokadaZajeta
from nexus_releases.lock import Blokada
from nexus_releases.prune import sprzataj, zamki_okna_cofniecia
from nexus_releases.release_integrity import NAZWA_ZAMKA
from nexus_releases.storage import Magazyn, magazyn_ekosystemu
from nexus_releases.versions import lista_wersji, wskazania_kanalow

WERSJE_EKOSYSTEMU = [f"2026020{numer}-100000-ec0000{numer}" for numer in range(1, 7)]


def zloz_zamek(ekosystem: Magazyn, wersja_ekosystemu: str, wersja_skladnika: str | None) -> None:
    katalog = ekosystem.wersje / wersja_ekosystemu
    katalog.mkdir(parents=True, exist_ok=True)
    skladniki = {"identity": {"version": wersja_skladnika}} if wersja_skladnika else {}
    (katalog / NAZWA_ZAMKA).write_text(json.dumps({"components": skladniki}))


@pytest.fixture
def ekosystem(magazyn: Magazyn) -> Magazyn:
    """Produkcja ekosystemu: zamek 6 → wersja Z[5], poprzednie 1-5 → Z[4], Z[3], Z[2], Z[1], Z[0].

    Kanał `test` stoi na pierwszym zamku (Z[0]); wersje Z[6] i Z[7] nie są w żadnym zamku.
    """
    magazyn_eko = magazyn_ekosystemu(magazyn.wersje.parents[2], magazyn.blokady)
    for numer, wersja in enumerate(WERSJE_EKOSYSTEMU):
        zloz_zamek(magazyn_eko, wersja, Z[numer])
        przestaw_kanal(magazyn_eko, "production", wersja, czekaj_s=0)
    przestaw_kanal(magazyn_eko, "test", WERSJE_EKOSYSTEMU[0], czekaj_s=0)
    return magazyn_eko


def test_zamki_obejmuja_kanaly_i_poprzednie(ekosystem: Magazyn) -> None:
    zamki = zamki_okna_cofniecia(ekosystem, "identity")
    assert sorted(wskazania_kanalow(ekosystem)) == WERSJE_EKOSYSTEMU
    assert [zamek.parent.name for zamek, _ in zamki] == WERSJE_EKOSYSTEMU
    assert {identyfikator for _, identyfikator in zamki} == {"identity"}


def test_sprzataj_zostawia_wersje_z_zamkow_okna_cofniecia(
    magazyn: Magazyn, ekosystem: Magazyn
) -> None:
    plan = sprzataj(magazyn, najnowszych=0, okno_cofniecia=(ekosystem, "identity"))
    assert plan == [Z[6], Z[7]]
    chronione = {
        w
        for zamek, _ in zamki_okna_cofniecia(ekosystem, "identity")
        for w in [json.loads(zamek.read_text())["components"]["identity"]["version"]]
    }
    assert chronione == set(Z[:6])


def test_wersja_wypadajaca_z_okna_cofniecia_przestaje_byc_chroniona(
    magazyn: Magazyn, ekosystem: Magazyn
) -> None:
    zloz_zamek(ekosystem, "20260207-100000-ec00007", Z[6])
    przestaw_kanal(ekosystem, "production", "20260207-100000-ec00007", czekaj_s=0)
    # Lista poprzednich ma 5 miejsc: zamek 1 (wersja Z[0]) wypadł z okna, ale kanał test go trzyma.
    assert Z[0] not in [
        json.loads((ekosystem.wersje / w / NAZWA_ZAMKA).read_text())["components"]["identity"][
            "version"
        ]
        for w in WERSJE_EKOSYSTEMU[1:]
    ]
    assert sprzataj(magazyn, najnowszych=0, okno_cofniecia=(ekosystem, "identity")) == [Z[7]]
    for wersja in [*WERSJE_EKOSYSTEMU[1:], "20260207-100000-ec00007"]:
        przestaw_kanal(ekosystem, "test", wersja, czekaj_s=0)
    # Wersja ekosystemu 1 zeszła z listy poprzednich kanału test, więc jej zamek nie chroni Z[0].
    assert sprzataj(magazyn, najnowszych=0, okno_cofniecia=(ekosystem, "identity")) == [Z[0], Z[7]]


def test_bez_okna_cofniecia_wersje_z_zamkow_nie_sa_chronione(magazyn: Magazyn) -> None:
    assert sprzataj(magazyn, najnowszych=0) == Z


def test_zamek_wskazanej_wersji_ekosystemu_jest_wymagany(
    magazyn: Magazyn, ekosystem: Magazyn
) -> None:
    (ekosystem.wersje / WERSJE_EKOSYSTEMU[2] / NAZWA_ZAMKA).unlink()
    with pytest.raises(BladIntegralnosci, match=WERSJE_EKOSYSTEMU[2]):
        sprzataj(
            magazyn,
            najnowszych=0,
            wykonaj=True,
            usun=lambda _: None,
            okno_cofniecia=(ekosystem, "identity"),
        )
    assert lista_wersji(magazyn.wersje) == Z


def test_zamek_bez_naszego_skladnika_nic_nie_chroni(magazyn: Magazyn, ekosystem: Magazyn) -> None:
    for wersja in WERSJE_EKOSYSTEMU:
        zloz_zamek(ekosystem, wersja, None)
    assert sprzataj(magazyn, najnowszych=0, okno_cofniecia=(ekosystem, "identity")) == Z


def test_sprzatanie_czeka_na_blokade_kanalu_ekosystemu(
    magazyn: Magazyn, ekosystem: Magazyn, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("NEXUS_PROMOTION_WAIT_S", "0.2")
    with Blokada(ekosystem.sciezka_blokady("production"), czekaj_s=0), pytest.raises(BlokadaZajeta):
        sprzataj(
            magazyn,
            najnowszych=0,
            wykonaj=True,
            usun=lambda _: None,
            okno_cofniecia=(ekosystem, "identity"),
        )
    assert lista_wersji(magazyn.wersje) == Z


def test_polecenie_prune_chroni_wersje_z_zamkow(
    magazyn: Magazyn, ekosystem: Magazyn, capsys: pytest.CaptureFixture[str]
) -> None:
    rejestr = magazyn.wersje.parents[2]
    argumenty = ["--releases", str(rejestr), "--locks", str(magazyn.blokady)]
    assert main([*argumenty, "--component", "identity", "prune", "--keep-latest", "0"]) == 0
    wyjscie = capsys.readouterr().out
    assert "do usunięcia (podgląd, bez --execute): 2" in wyjscie
    assert Z[6] in wyjscie and Z[7] in wyjscie and Z[5] not in wyjscie
    assert main([*argumenty, "--ecosystem", "prune", "--keep-latest", "0"]) == 0
    assert "podgląd" in capsys.readouterr().out
