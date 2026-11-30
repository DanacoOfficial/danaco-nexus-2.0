# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Polecenie `python -m services.render`: kody wyjścia i brak zapisu przy błędzie."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from paths import KORZEN

WARTOSCI = "KONTO=danaco-nexus\nPUSTA=\n"


def _uruchom(*argumenty: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "services.render", *map(str, argumenty)],
        capture_output=True,
        text=True,
        check=False,
        cwd=KORZEN / "apps",
    )


def _przygotuj(katalog: Path) -> tuple[Path, Path]:
    wartosci = katalog / "wartosci.env"
    wartosci.write_text(WARTOSCI, encoding="utf-8")
    szablony = katalog / "szablony"
    szablony.mkdir()
    (szablony / "a.service.template").write_text("User=@KONTO@\n", encoding="utf-8")
    return wartosci, szablony


def test_jednostki_zapisuja_sprawdzaja_i_wykrywaja_roznice(tmp_path: Path) -> None:
    wartosci, szablony = _przygotuj(tmp_path)
    cel = tmp_path / "cel"
    polecenie = ("jednostki", "--wartosci", wartosci, "--szablony", szablony, "--do", cel)

    assert _uruchom(*polecenie, "--bez-naglowka").returncode == 0
    assert (cel / "a.service").read_text(encoding="utf-8") == "User=danaco-nexus\n"
    assert _uruchom(*polecenie, "--bez-naglowka", "--sprawdz").returncode == 0
    (cel / "a.service").write_text("User=ktos\n", encoding="utf-8")
    rozny = _uruchom(*polecenie, "--bez-naglowka", "--sprawdz")
    assert rozny.returncode == 1 and "RÓŻNICA  a.service" in rozny.stdout
    assert (cel / "a.service").read_text(encoding="utf-8") == "User=ktos\n", (
        "--sprawdz nie zapisuje"
    )


def test_jednostki_nie_zapisuja_w_katalogu_szablonow(tmp_path: Path) -> None:
    wartosci, szablony = _przygotuj(tmp_path)
    wynik = _uruchom("jednostki", "--wartosci", wartosci, "--szablony", szablony, "--do", szablony)
    assert wynik.returncode == 2 and "katalog szablonów" in wynik.stderr, wynik.stderr
    assert [p.name for p in szablony.iterdir()] == ["a.service.template"]


def test_jednostki_z_pustym_symbolem_koncza_sie_bledem_bez_zapisu(tmp_path: Path) -> None:
    wartosci, szablony = _przygotuj(tmp_path)
    (szablony / "b.service.template").write_text("User=@PUSTA@\n", encoding="utf-8")
    cel = tmp_path / "cel"
    wynik = _uruchom("jednostki", "--wartosci", wartosci, "--szablony", szablony, "--do", cel)
    assert wynik.returncode == 2 and "b.service.template:1: PUSTA jest pusta" in wynik.stderr
    assert not cel.exists()


def test_konfiguracja_na_wyjscie_do_pliku_i_sprawdzenie(tmp_path: Path) -> None:
    wartosci, _ = _przygotuj(tmp_path)
    szablon, wynik = tmp_path / "valkey.conf.template", tmp_path / "valkey.conf"
    szablon.write_text("user {{KONTO}}\n", encoding="utf-8")

    assert _uruchom("konfiguracja", szablon, "-w", wartosci).stdout == "user danaco-nexus\n"
    polecenie = ("konfiguracja", szablon, "-w", wartosci, "-o", wynik)
    assert _uruchom(*polecenie, "--tryb", "640").returncode == 0
    assert wynik.stat().st_mode & 0o777 == 0o640
    assert _uruchom(*polecenie, "--sprawdz").returncode == 0

    wynik.write_text(wynik.read_text(encoding="utf-8") + "maxmemory 1gb\n", encoding="utf-8")
    rozny = _uruchom(*polecenie, "--sprawdz")
    assert rozny.returncode == 1 and "-maxmemory 1gb" in rozny.stdout
    assert wynik.read_text(encoding="utf-8").endswith("maxmemory 1gb\n"), "--sprawdz nie zapisuje"


def test_konfiguracja_z_brakujacym_symbolem_nie_zostawia_pliku(tmp_path: Path) -> None:
    wartosci, _ = _przygotuj(tmp_path)
    szablon = tmp_path / "usluga.conf.template"
    szablon.write_text("dir {{BRAK}}/usluga\n", encoding="utf-8")
    wynik = _uruchom("konfiguracja", szablon, "-w", wartosci, "-o", tmp_path / "usluga.conf")
    assert wynik.returncode == 2 and "BRAK" in wynik.stderr
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "szablony",
        "usluga.conf.template",
        "wartosci.env",
    ]


def test_sprawdzenie_konfiguracji_wymaga_pliku_wynikowego(tmp_path: Path) -> None:
    wartosci, _ = _przygotuj(tmp_path)
    szablon = tmp_path / "x.template"
    szablon.write_text("x\n", encoding="utf-8")
    wynik = _uruchom("konfiguracja", szablon, "-w", wartosci, "--sprawdz")
    assert wynik.returncode == 2 and "--sprawdz wymaga -o WYNIK" in wynik.stderr
