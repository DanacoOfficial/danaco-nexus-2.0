# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Manifest sum, jego weryfikacja i utwardzenie wersji."""

from __future__ import annotations

import hashlib
import os
import stat
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from nexus_releases.errors import BladIntegralnosci, BladWydania
from nexus_releases.version import (
    NAZWA_MANIFESTU,
    oblicz_sumy,
    odczytaj_manifest,
    utrwal,
    utwardz,
    weryfikuj_manifest,
    zapisz_manifest,
)


@pytest.fixture
def wersja(tmp_path: Path) -> Iterator[Path]:
    """Katalog wersji z `pliki/`; po teście zwraca prawo zapisu, by pytest mógł go sprzątnąć."""
    korzen = tmp_path / "wersja.tmp"
    (korzen / "files" / "dist").mkdir(parents=True)
    (korzen / "files" / "app.py").write_text("print('x')\n")
    (korzen / "files" / "dist" / "index.html").write_text("<html></html>")
    (korzen / "files" / "uruchom.sh").write_text("#!/bin/sh\n")
    (korzen / "files" / "uruchom.sh").chmod(0o755)
    yield korzen
    for sciezka in [korzen, *korzen.rglob("*"), tmp_path / "wersja"]:
        if sciezka.exists() and not sciezka.is_symlink():
            sciezka.chmod(0o755)


def test_manifest_ma_format_sha256sum_i_kolejnosc_bajtowa(wersja: Path) -> None:
    manifest = wersja / NAZWA_MANIFESTU
    suma = zapisz_manifest(wersja / "files", manifest)
    tresc = manifest.read_text()
    sumy = {
        "app.py": hashlib.sha256(b"print('x')\n").hexdigest(),
        "dist/index.html": hashlib.sha256(b"<html></html>").hexdigest(),
        "uruchom.sh": hashlib.sha256(b"#!/bin/sh\n").hexdigest(),
    }
    assert tresc == "".join(f"{s}  ./{p}\n" for p, s in sumy.items())
    assert suma == hashlib.sha256(tresc.encode()).hexdigest()
    assert odczytaj_manifest(manifest) == sumy
    assert not (wersja / f".{NAZWA_MANIFESTU}.nowy").exists()


def test_dowiazania_w_pliki_nie_wchodza_do_manifestu(wersja: Path) -> None:
    os.symlink("app.py", wersja / "files" / "alias.py")
    assert "alias.py" not in oblicz_sumy(wersja / "files")


def test_weryfikacja_przechodzi_dla_nietknietej_wersji(wersja: Path) -> None:
    manifest = wersja / NAZWA_MANIFESTU
    suma = zapisz_manifest(wersja / "files", manifest)
    weryfikuj_manifest(wersja / "files", manifest, suma)


@pytest.mark.parametrize(
    ("zmiana", "oczekiwany_opis"),
    [
        (lambda pliki: (pliki / "app.py").write_text("zmiana"), "zmienione ['app.py']"),
        (lambda pliki: (pliki / "dist" / "index.html").unlink(), "brakuje ['dist/index.html']"),
        (lambda pliki: (pliki / "nowy.txt").write_text("x"), "nadmiarowe ['nowy.txt']"),
    ],
    ids=["zmieniony", "brakujacy", "nadmiarowy"],
)
def test_weryfikacja_wykrywa_zmiany(
    wersja: Path, zmiana: Callable[[Path], object], oczekiwany_opis: str
) -> None:
    manifest = wersja / NAZWA_MANIFESTU
    zapisz_manifest(wersja / "files", manifest)
    zmiana(wersja / "files")
    with pytest.raises(BladIntegralnosci, match=oczekiwany_opis.replace("[", r"\[")):
        weryfikuj_manifest(wersja / "files", manifest)


def test_weryfikacja_wykrywa_podmiane_manifestu(wersja: Path) -> None:
    manifest = wersja / NAZWA_MANIFESTU
    suma = zapisz_manifest(wersja / "files", manifest)
    (wersja / "files" / "app.py").write_text("podmiana")
    zapisz_manifest(wersja / "files", manifest)
    with pytest.raises(BladIntegralnosci, match="Suma"):
        weryfikuj_manifest(wersja / "files", manifest, suma)


def test_niepoprawny_wiersz_manifestu(wersja: Path) -> None:
    manifest = wersja / NAZWA_MANIFESTU
    manifest.write_text("to nie jest suma\n")
    with pytest.raises(BladIntegralnosci, match="wiersz 1"):
        odczytaj_manifest(manifest)


def test_utwardzenie_odbiera_zapis_zachowujac_bit_wykonywania(wersja: Path) -> None:
    os.symlink("app.py", wersja / "files" / "alias.py")
    utwardz(wersja)
    for sciezka in [wersja, *wersja.rglob("*")]:
        if not sciezka.is_symlink():
            assert not stat.S_IMODE(sciezka.stat().st_mode) & 0o222, sciezka
    assert stat.S_IMODE((wersja / "files" / "uruchom.sh").stat().st_mode) == 0o555
    assert stat.S_IMODE((wersja / "files" / "app.py").stat().st_mode) == 0o444
    assert stat.S_IMODE((wersja / "files").stat().st_mode) == 0o555


def test_utrwal_przemianowuje_po_utwardzeniu_i_nie_nadpisuje(wersja: Path, tmp_path: Path) -> None:
    docelowa = tmp_path / "wersja"
    utrwal(wersja, docelowa)
    assert docelowa.is_dir() and not wersja.exists()
    assert not stat.S_IMODE((docelowa / "files" / "app.py").stat().st_mode) & 0o222
    drugi = tmp_path / "wersja2.tmp"
    drugi.mkdir()
    with pytest.raises(BladWydania, match="niezmienne"):
        utrwal(drugi, docelowa)
    assert drugi.is_dir()


def test_virtual_environment_is_outside_checksums(tmp_path: Path) -> None:
    pliki = tmp_path / "files"
    (pliki / ".venv" / "bin").mkdir(parents=True)
    (pliki / ".venv" / "bin" / "python").write_text("x")
    (pliki / "app.py").write_text("print(1)\n")
    (pliki / "sub" / ".venv").mkdir(parents=True)
    (pliki / "sub" / ".venv" / "plik").write_text("y")
    assert set(oblicz_sumy(pliki)) == {"app.py", "sub/.venv/plik"}
