# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Lista wersji z kanałami i danymi z manifestu."""

from __future__ import annotations

import json
import os

import pytest

from conftest import WERSJE as Z
from nexus_releases.channels import przestaw_kanal
from nexus_releases.errors import BladIntegralnosci
from nexus_releases.storage import Magazyn
from nexus_releases.versions import informacje_o_wersjach, lista_wersji


def test_lista_wersji_pomija_wpisy_ukryte_tymczasowe_i_pliki(magazyn: Magazyn) -> None:
    (magazyn.wersje / ".ukryta").mkdir()
    (magazyn.wersje / "20260109-120000-abc0009.tmp").mkdir()
    (magazyn.wersje / "plik.txt").write_text("x")
    assert lista_wersji(magazyn.wersje) == Z


def test_lista_wersji_bez_katalogu_jest_pusta(magazyn: Magazyn) -> None:
    assert lista_wersji(magazyn.wersje / "brak") == []


def test_informacje_laczy_kanaly_z_manifestem(magazyn: Magazyn) -> None:
    for wersja in Z[:3]:
        przestaw_kanal(magazyn, "internal", wersja, czekaj_s=0)
    przestaw_kanal(magazyn, "staging", Z[3], czekaj_s=0)
    manifest = {
        "commit": "9c0d11aa5e3f",
        "source": {"pull_request": 41},
        "rollback_floor": Z[0],
    }
    (magazyn.wersje / Z[2] / "manifest.json").write_text(json.dumps(manifest))

    informacje = {opis.wersja: opis for opis in informacje_o_wersjach(magazyn)}
    assert len(informacje) == len(Z)
    biezaca = informacje[Z[2]]
    assert biezaca.kanaly == ("internal",)
    assert (biezaca.commit, biezaca.pull_request, biezaca.rollback_floor) == (
        "9c0d11aa5e3f",
        41,
        Z[0],
    )
    assert biezaca.przyjeto is not None and biezaca.przyjeto.endswith("Z")
    assert not biezaca.do_cofniecia
    assert informacje[Z[1]].kanaly == ("internal-previous/1",)
    assert informacje[Z[1]].do_cofniecia
    assert informacje[Z[3]].kanaly == ("staging",)
    assert informacje[Z[7]].kanaly == ()
    assert informacje[Z[7]].commit is None and informacje[Z[7]].przyjeto is None


def test_podpis_manifestu_wyznacza_date_przyjecia(magazyn: Magazyn) -> None:
    wersja = magazyn.wersje / Z[0]
    (wersja / "manifest.json").write_text("{}")
    (wersja / "manifest.json.bundle").write_text("{}")
    os.utime(wersja / "manifest.json.bundle", (1_700_000_000, 1_700_000_000))
    assert informacje_o_wersjach(magazyn)[0].przyjeto == "2023-11-14T22:13:20Z"


def test_uszkodzony_manifest_to_blad_integralnosci(magazyn: Magazyn) -> None:
    (magazyn.wersje / Z[0] / "manifest.json").write_text("{nie json")
    with pytest.raises(BladIntegralnosci, match="manifest"):
        informacje_o_wersjach(magazyn)
