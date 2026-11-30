# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Render jednostek Nexusa 2.0: nagłówek o pochodzeniu, układ katalogu szablonów i polecenie `jednostki`."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from paths import KORZEN, SZABLONY, WARTOSCI_JEDNOSTEK, WARTOSCI_SERWERA, wartosci_katalogu
from services.units import naglowek, renderuj_katalog


@pytest.mark.parametrize("katalog", sorted(WARTOSCI_JEDNOSTEK))
def test_naglowek_wskazuje_szablon_wartosci_i_renderer(katalog: str) -> None:
    plik_wartosci = WARTOSCI_JEDNOSTEK[katalog]
    z_naglowkiem = renderuj_katalog(SZABLONY / katalog, wartosci_katalogu(katalog), plik_wartosci)
    bez_naglowka = renderuj_katalog(SZABLONY / katalog, wartosci_katalogu(katalog), None)
    for nazwa, tekst in z_naglowkiem.items():
        zrodlo = f"{katalog}/{nazwa}.template"
        assert tekst.startswith(naglowek(zrodlo, plik_wartosci)), nazwa
        assert (
            f"apps/services/templates/{zrodlo} i wartości {plik_wartosci}" in tekst.splitlines()[0]
        )
        assert "(apps/services/render.py)" in tekst.splitlines()[1]
    assert {n: t.split("\n", 2)[2] for n, t in z_naglowkiem.items()} == bez_naglowka


def test_szablony_jednostek_leza_tylko_w_podkatalogach() -> None:
    pliki = [p.name for p in SZABLONY.iterdir() if p.is_file() and p.name != "README.md"]
    assert not pliki, pliki


@pytest.mark.parametrize("katalog", sorted(WARTOSCI_JEDNOSTEK))
def test_polecenie_sprawdz_nie_widzi_roznicy_z_wlasnym_wynikiem(
    katalog: str, tmp_path: Path
) -> None:
    polecenie = [
        sys.executable,
        "-m",
        "services.render",
        "jednostki",
        "--szablony",
        str(SZABLONY / katalog),
        "--wartosci",
        str(WARTOSCI_SERWERA / WARTOSCI_JEDNOSTEK[katalog]),
        "--do",
        str(tmp_path),
        "--bez-naglowka",
    ]
    zapis = subprocess.run(
        polecenie, capture_output=True, text=True, check=False, cwd=KORZEN / "apps"
    )
    assert zapis.returncode == 0, zapis.stderr[-500:]
    sprawdzenie = subprocess.run(
        [*polecenie, "--sprawdz"], capture_output=True, text=True, check=False, cwd=KORZEN / "apps"
    )
    assert sprawdzenie.returncode == 0 and "RÓŻNICA" not in sprawdzenie.stdout
    assert sprawdzenie.stdout.count("OK       ") == len(
        list((SZABLONY / katalog).glob("*.template"))
    )


def test_polecenie_jednostki_wymaga_katalogu_szablonow(tmp_path: Path) -> None:
    wynik = subprocess.run(
        [
            sys.executable,
            "-m",
            "services.render",
            "jednostki",
            "--wartosci",
            str(WARTOSCI_SERWERA / "values-postgres-ci.env"),
            "--do",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        check=False,
        cwd=KORZEN / "apps",
    )
    assert wynik.returncode == 2 and "--szablony" in wynik.stderr
