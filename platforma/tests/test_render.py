"""Render dla serwera ns341156 jest identyczny z jednostkami i plikami usług z nexus-ai (różnica pusta).

Wzorce w ``tests/reference/ns341156`` to wynik rendererów i szablonów z repozytorium nexus-ai (gałąź main,
commit 422d801f) dla tego samego pliku wartości, bez nagłówka o pochodzeniu.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from paths import (
    KORZEN,
    SZABLONY,
    WARTOSCI_NS341156,
    WZORCE,
    jednostki_ns341156,
    wartosci_ns341156,
)
from services.units import naglowek, renderuj_katalog

WZORCE_JEDNOSTEK = WZORCE / "units"


def test_render_ns341156_jest_identyczny_ze_wzorcami() -> None:
    wzorce = {p.name: p.read_text(encoding="utf-8") for p in WZORCE_JEDNOSTEK.iterdir()}
    wyrenderowane = jednostki_ns341156()
    assert sorted(wyrenderowane) == sorted(wzorce)
    for nazwa, tekst in wzorce.items():
        assert wyrenderowane[nazwa] == tekst, nazwa


def test_naglowek_wskazuje_szablon_wartosci_i_renderer() -> None:
    z_naglowkiem = renderuj_katalog(SZABLONY, wartosci_ns341156(), WARTOSCI_NS341156.name)
    for nazwa, tekst in z_naglowkiem.items():
        zrodlo = f"{nazwa}.template"
        assert tekst.startswith(naglowek(zrodlo, WARTOSCI_NS341156.name)), nazwa
        assert (
            f"apps/services/templates/{zrodlo} i wartości {WARTOSCI_NS341156.name}"
            in tekst.splitlines()[0]
        )
        assert "(apps/services/render.py)" in tekst.splitlines()[1]
    assert {n: t.split("\n", 2)[2] for n, t in z_naglowkiem.items()} == jednostki_ns341156()


def test_repozytorium_trzyma_tylko_szablony_jednostek() -> None:
    pliki = [p for p in SZABLONY.iterdir() if p.is_file() and p.name != "README.md"]
    assert pliki and all(p.suffix == ".template" for p in pliki)


def test_polecenie_sprawdz_nie_widzi_roznicy_ze_wzorcami_jednostek() -> None:
    wynik = subprocess.run(
        [
            sys.executable,
            "-m",
            "services.render",
            "jednostki",
            "--wartosci",
            str(WARTOSCI_NS341156),
            "--do",
            str(WZORCE_JEDNOSTEK),
            "--bez-naglowka",
            "--sprawdz",
        ],
        capture_output=True,
        text=True,
        check=False,
        cwd=KORZEN / "apps",
    )
    assert wynik.returncode == 0, wynik.stdout[-1500:]
    assert wynik.stdout.count("OK       ") == 21 and "RÓŻNICA" not in wynik.stdout


@pytest.mark.parametrize(
    "plik",
    sorted(
        p.relative_to(WZORCE / "configs") for p in (WZORCE / "configs").rglob("*") if p.is_file()
    ),
    ids=str,
)
def test_polecenie_sprawdz_nie_widzi_roznicy_ze_wzorcami_plikow_uslug(plik: Path) -> None:
    szablon = KORZEN / "apps" / "services" / "templates" / "configs" / f"{plik}.template"
    wynik = subprocess.run(
        [
            sys.executable,
            "-m",
            "services.render",
            "konfiguracja",
            str(szablon),
            "-w",
            str(WARTOSCI_NS341156),
            "-o",
            str(WZORCE / "configs" / plik),
            "--sprawdz",
        ],
        capture_output=True,
        text=True,
        check=False,
        cwd=KORZEN / "apps",
    )
    assert wynik.returncode == 0 and wynik.stdout == "", wynik.stdout[-1500:]
