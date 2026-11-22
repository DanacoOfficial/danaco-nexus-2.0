# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Układ rejestru: ścieżki, blokady i walidacja nazw."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import WERSJE
from nexus_releases.errors import BladUzycia, BrakWersji
from nexus_releases.storage import (
    Magazyn,
    magazyn_ekosystemu,
    magazyn_skladnika,
    poprawna_wersja,
)


def test_magazyn_skladnika_dzieli_jedna_blokade_miedzy_kanaly(tmp_path: Path) -> None:
    magazyn = magazyn_skladnika(tmp_path / "releases", "identity", tmp_path / "locks")
    assert magazyn.wersje == tmp_path / "releases" / "apps" / "identity" / "versions"
    assert magazyn.kanal("internal").name == "internal"
    assert magazyn.katalog_poprzednich("staging").name == "staging-previous"
    oczekiwana = tmp_path / "locks" / "staging" / "identity.lock"
    assert magazyn.sciezka_blokady("staging") == oczekiwana
    assert magazyn.sciezka_blokady("internal") == oczekiwana


def test_magazyn_ekosystemu_ma_blokade_na_kanal(tmp_path: Path) -> None:
    magazyn = magazyn_ekosystemu(tmp_path / "releases", tmp_path / "locks")
    assert magazyn.kanaly == tmp_path / "releases" / "ecosystem" / "channels"
    assert magazyn.sciezka_blokady("test") == tmp_path / "locks" / "test.lock"
    assert magazyn.sciezka_blokady("production") == tmp_path / "locks" / "production.lock"


@pytest.mark.parametrize("identyfikator", ["", "../x", "Identity", "a b", "1abc"])
def test_niepoprawny_identyfikator_skladnika(tmp_path: Path, identyfikator: str) -> None:
    with pytest.raises(BladUzycia):
        magazyn_skladnika(tmp_path, identyfikator, tmp_path)


def test_nieznany_kanal_to_blad_uzycia(magazyn: Magazyn) -> None:
    with pytest.raises(BladUzycia, match="production"):
        magazyn.kanal("production")


@pytest.mark.parametrize(
    ("nazwa", "poprawna"),
    [
        ("20261118-142233-9c0d11aa", True),
        ("20261118-142233-9c0d11a", True),
        ("20261118-142233-9C0D11AA", False),
        ("../20261118-142233-9c0d11aa", False),
        ("20261118-142233-9c0d11aa.tmp", False),
        ("", False),
    ],
)
def test_poprawna_wersja(nazwa: str, poprawna: bool) -> None:
    assert poprawna_wersja(nazwa) is poprawna


def test_sprawdz_wersje(magazyn: Magazyn) -> None:
    assert magazyn.sprawdz_wersje(WERSJE[0]) == magazyn.wersje / WERSJE[0]
    with pytest.raises(BrakWersji):
        magazyn.sprawdz_wersje("20300101-000000-deadbeef")
    with pytest.raises(BladUzycia):
        magazyn.sprawdz_wersje("../../etc")
