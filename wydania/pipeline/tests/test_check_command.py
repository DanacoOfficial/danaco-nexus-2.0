# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Polecenie `check`: kod wyjścia i wydruk kontroli integralności."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import WERSJE as Z
from conftest import zbuduj_ekosystem
from nexus_releases.cli import main
from nexus_releases.storage import Magazyn


def uruchom(magazyn: Magazyn, *argumenty: str) -> int:
    rejestr = magazyn.wersje.parents[2]
    return main(["--releases", str(rejestr), "--locks", str(magazyn.blokady), *argumenty])


def test_polecenie_check_zwraca_kod_1_przy_zmianie_bajtu(
    rejestr: Magazyn, capsys: pytest.CaptureFixture[str]
) -> None:
    assert uruchom(rejestr, "--component", "identity", "check") == 0
    assert "sprawdzone wersje: 3, niezgodne: 0" in capsys.readouterr().out

    plik = rejestr.wersje / Z[0] / "files" / "app.py"
    plik.write_text("zmiana\n")
    assert uruchom(rejestr, "--component", "identity", "check") == 1
    wyjscie = capsys.readouterr().out
    assert f"apps/identity  {Z[0]}  internal-previous/2  BŁĄD" in wyjscie
    assert "niezgodne: 1" in wyjscie

    assert uruchom(rejestr, "--all", "check", "--json") == 1
    wiersze = json.loads(capsys.readouterr().out)
    assert [(w["version"], w["ok"]) for w in wiersze] == [(Z[0], False), (Z[1], True), (Z[2], True)]


def test_check_dla_ekosystemu_i_all_poza_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rejestr, blokady = tmp_path / "releases", tmp_path / "locks"
    zbuduj_ekosystem(rejestr, blokady, Z[0], {"components": {}})
    wspolne = ["--releases", str(rejestr), "--locks", str(blokady)]
    assert main([*wspolne, "--ecosystem", "check"]) == 0
    assert "ecosystem" in capsys.readouterr().out
    assert main([*wspolne, "--all", "versions"]) == 2
