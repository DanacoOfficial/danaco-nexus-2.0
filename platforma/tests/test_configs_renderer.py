# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Renderer plików usług: symbole {{NAZWA}}."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from services import configs
from services.errors import BladSzablonu


def test_symbol_bez_wartosci_zatrzymuje_renderowanie() -> None:
    with pytest.raises(BladSzablonu, match="DANE"):
        configs.renderuj("dir {{DANE}}/valkey\n", {"KONTO": "danaco-nexus"})


def test_komunikat_wymienia_wszystkie_brakujace_symbole() -> None:
    with pytest.raises(BladSzablonu, match="brak wartości: A, B"):
        configs.renderuj("{{B}} {{A}} {{B}}\n", {})


@pytest.mark.parametrize("tekst", ["{{dane}}/x", "{{ DANE }}/x", "{{DANE/x", "{{{DANE}}/x"])
def test_niepoprawny_symbol_zatrzymuje_renderowanie(tekst: str) -> None:
    with pytest.raises(BladSzablonu, match="bez poprawnego symbolu"):
        configs.renderuj(tekst, {"DANE": "/dane"})


def test_podstawia_powtorzone_symbole_i_zachowuje_konce_wierszy() -> None:
    assert configs.renderuj("{{A}}\r\n{{A}}-{{B}}\n", {"A": "x", "B": ""}) == "x\r\nx-\n"


def test_zapis_zachowuje_prawa_istniejacego_pliku(tmp_path: Path) -> None:
    plik = tmp_path / "valkey.conf"
    configs.zapisz(plik, "a\n", None)
    assert stat.S_IMODE(plik.stat().st_mode) == 0o644
    plik.chmod(0o600)
    configs.zapisz(plik, "b\n", None)
    assert stat.S_IMODE(plik.stat().st_mode) == 0o600
    configs.zapisz(plik, "c\n", 0o640)
    assert stat.S_IMODE(plik.stat().st_mode) == 0o640


def test_porownanie_wskazuje_brak_pliku_i_roznice(tmp_path: Path) -> None:
    szablon, wynik = tmp_path / "x.template", tmp_path / "x"
    assert configs.porownaj(szablon, wynik, "a\n") == [f"{wynik}: brak pliku\n"]
    wynik.write_text("a\n", encoding="utf-8")
    assert configs.porownaj(szablon, wynik, "a\n") == []
    assert "-a\n" in configs.porownaj(szablon, wynik, "b\n")
