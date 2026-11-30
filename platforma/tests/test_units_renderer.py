# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Renderer jednostek systemd: symbole @NAZWA@ i wiersze warunkowe @?NAZWA@."""

from __future__ import annotations

from pathlib import Path

import pytest

from services import units
from services.errors import BladSzablonu

WARTOSCI = {"KONTO": "danaco-nexus", "JEZYK": "", "FLAGA": "tak"}


def test_podstawia_wartosci_i_obsluguje_wiersze_warunkowe() -> None:
    assert units.renderuj("User=@KONTO@\n", WARTOSCI) == "User=danaco-nexus\n"
    assert units.renderuj("A=1\n@?JEZYK@Environment=LANG=@JEZYK@\nB=2\n", WARTOSCI) == "A=1\nB=2\n"
    assert units.renderuj("@?FLAGA@Wants=x.service\n", WARTOSCI) == "Wants=x.service\n"


@pytest.mark.parametrize(
    ("szablon", "komunikat"),
    [
        ("User=@JEZYK@\n", "jest pusta"),
        ("User=@BRAK@\n", "brak BRAK"),
        ("  @?FLAGA@Wants=x.service\n", "na początku wiersza"),
        ("User=@konto@\n", "nierozpoznany symbol @konto@"),
        ("@?BRAK@Wants=x.service\n", "brak BRAK"),
    ],
)
def test_odrzuca_to_co_daloby_zla_jednostke(szablon: str, komunikat: str) -> None:
    with pytest.raises(BladSzablonu, match=komunikat):
        units.renderuj(szablon, WARTOSCI)


def test_flaga_nie_nie_wlacza_wiersza() -> None:
    with pytest.raises(BladSzablonu, match="wyłącza go pusta wartość"):
        units.renderuj("@?FLAGA@Wants=x.service\n", {"FLAGA": "nie"})


def test_blad_wskazuje_szablon_i_wiersz() -> None:
    with pytest.raises(BladSzablonu, match=r"api.template:2: brak BRAK"):
        units.renderuj("A=1\nB=@BRAK@\n", WARTOSCI, "api.template")


def _katalog_szablonow(katalog: Path) -> Path:
    katalog.mkdir()
    (katalog / "a.service.template").write_text("User=@KONTO@\n", encoding="utf-8")
    (katalog / "b.timer.template").write_text("OnBootSec=1min\n", encoding="utf-8")
    return katalog


def test_katalog_ma_naglowek_z_pochodzeniem_albo_go_nie_ma(tmp_path: Path) -> None:
    szablony = _katalog_szablonow(tmp_path / "szablony")
    z_naglowkiem = units.renderuj_katalog(szablony, WARTOSCI, "wartosci.env")
    assert sorted(z_naglowkiem) == ["a.service", "b.timer"]
    assert z_naglowkiem["a.service"].startswith(
        "# Wygenerowano z szablonu apps/services/templates/a.service.template"
    )
    assert units.renderuj_katalog(szablony, WARTOSCI, None)["a.service"] == "User=danaco-nexus\n"


def test_katalog_bez_szablonow_jest_bledem(tmp_path: Path) -> None:
    with pytest.raises(BladSzablonu, match="brak szablonów"):
        units.renderuj_katalog(tmp_path, WARTOSCI, None)


def test_zapis_i_porownanie_z_katalogiem(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wyrenderowane = units.renderuj_katalog(_katalog_szablonow(tmp_path / "s"), WARTOSCI, None)
    cel = tmp_path / "cel"
    units.zapisz(cel, wyrenderowane)
    assert (cel / "a.service").read_text(encoding="utf-8") == "User=danaco-nexus\n"
    assert oct((cel / "a.service").stat().st_mode & 0o777) == "0o644"
    capsys.readouterr()

    assert units.porownaj(cel, wyrenderowane) == 0
    assert capsys.readouterr().out.splitlines() == ["OK       a.service", "OK       b.timer"]

    (cel / "a.service").write_text("User=ktos\n", encoding="utf-8")
    (cel / "b.timer").unlink()
    assert units.porownaj(cel, wyrenderowane) == 2
    wyjscie = capsys.readouterr().out
    assert (
        "RÓŻNICA  a.service" in wyjscie
        and "-User=ktos" in wyjscie
        and "+User=danaco-nexus" in wyjscie
    )
    assert "BRAK     b.timer" in wyjscie
