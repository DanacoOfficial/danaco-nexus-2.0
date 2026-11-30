# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rozpakowanie archiwów: poziomy katalogów, prawa wykonania i odmowa wyjścia poza cel."""

from __future__ import annotations

import tarfile
import zipfile
from pathlib import Path

import pytest

from archives import dodaj_do_tar, zrob_tar, zrob_zip
from server.archive import rozpakuj
from server.errors import BladInstalacji


def test_tar_pomija_katalog_nadrzedny_i_zachowuje_prawo_wykonania(tmp_path: Path) -> None:
    archiwum = zrob_tar(
        tmp_path / "a.tar.gz",
        {"prog-1/bin/prog": b"#!/bin/sh\n", "prog-1/README": b"x"},
        ("prog-1/bin/prog",),
    )
    rozpakuj(archiwum, "tar.gz", tmp_path / "cel", 1)
    assert (tmp_path / "cel/README").read_bytes() == b"x"
    assert (tmp_path / "cel/bin/prog").stat().st_mode & 0o111


def test_zip_pomija_katalog_nadrzedny_i_zachowuje_prawo_wykonania(tmp_path: Path) -> None:
    archiwum = zrob_zip(
        tmp_path / "a.zip", {"prog/prog": b"bin", "prog/lib/a.txt": b"a"}, ("prog/prog",)
    )
    rozpakuj(archiwum, "zip", tmp_path / "cel", 1)
    assert (tmp_path / "cel/prog").stat().st_mode & 0o111
    assert not (tmp_path / "cel/lib/a.txt").stat().st_mode & 0o111


def test_zero_poziomow_zostawia_sciezki(tmp_path: Path) -> None:
    archiwum = zrob_tar(tmp_path / "a.tar.gz", {"qdrant": b"bin"})
    rozpakuj(archiwum, "tar.gz", tmp_path / "cel", 0)
    assert (tmp_path / "cel/qdrant").is_file()


@pytest.mark.parametrize("nazwa", ["../ucieczka", "/bezwzgledna", "a/../../ucieczka"])
def test_tar_odrzuca_niebezpieczne_sciezki(tmp_path: Path, nazwa: str) -> None:
    archiwum = zrob_tar(tmp_path / "a.tar.gz", {nazwa: b"x"})
    with pytest.raises(BladInstalacji, match="niedozwolona ścieżka"):
        rozpakuj(archiwum, "tar.gz", tmp_path / "cel", 0)
    assert not (tmp_path / "ucieczka").exists()


def test_zip_odrzuca_niebezpieczna_sciezke(tmp_path: Path) -> None:
    archiwum = zrob_zip(tmp_path / "a.zip", {"../ucieczka": b"x"})
    with pytest.raises(BladInstalacji, match="niedozwolona ścieżka"):
        rozpakuj(archiwum, "zip", tmp_path / "cel", 0)


@pytest.mark.parametrize("cel", ["/etc/passwd", "../../poza", "a/../../../poza"])
def test_tar_odrzuca_dowiazanie_poza_katalog(tmp_path: Path, cel: str) -> None:
    wpis = tarfile.TarInfo("dowiazanie")
    wpis.type = tarfile.SYMTYPE
    wpis.linkname = cel
    archiwum = dodaj_do_tar(tmp_path / "a.tar.gz", wpis)
    with pytest.raises(BladInstalacji, match="wychodzi poza katalog"):
        rozpakuj(archiwum, "tar.gz", tmp_path / "cel", 0)


def test_tar_przyjmuje_dowiazanie_wewnatrz_katalogu(tmp_path: Path) -> None:
    wpis = tarfile.TarInfo("bin/alias")
    wpis.type = tarfile.SYMTYPE
    wpis.linkname = "../lib/prog"
    archiwum = dodaj_do_tar(tmp_path / "a.tar.gz", wpis)
    rozpakuj(archiwum, "tar.gz", tmp_path / "cel", 0)
    assert (tmp_path / "cel/bin/alias").is_symlink()


def test_tar_odrzuca_plik_specjalny(tmp_path: Path) -> None:
    wpis = tarfile.TarInfo("urzadzenie")
    wpis.type = tarfile.CHRTYPE
    archiwum = dodaj_do_tar(tmp_path / "a.tar.gz", wpis)
    with pytest.raises(BladInstalacji, match="plik specjalny"):
        rozpakuj(archiwum, "tar.gz", tmp_path / "cel", 0)


def test_tar_dowiazanie_twarde_poza_katalogiem_nadrzednym_jest_odrzucane(tmp_path: Path) -> None:
    wpis = tarfile.TarInfo("prog-1/twarde")
    wpis.type = tarfile.LNKTYPE
    wpis.linkname = "prog-1"
    archiwum = dodaj_do_tar(tmp_path / "a.tar.gz", wpis)
    with pytest.raises(BladInstalacji, match="dowiązanie twarde"):
        rozpakuj(archiwum, "tar.gz", tmp_path / "cel", 1)


def test_uszkodzone_archiwum_daje_blad_instalacji(tmp_path: Path) -> None:
    archiwum = tmp_path / "a.tar.gz"
    archiwum.write_bytes(b"to nie jest archiwum")
    with pytest.raises(BladInstalacji, match="archiwum"):
        rozpakuj(archiwum, "tar.gz", tmp_path / "cel", 0)
    zip_ = tmp_path / "a.zip"
    zip_.write_bytes(b"to nie jest zip")
    with pytest.raises(BladInstalacji, match="archiwum"):
        rozpakuj(zip_, "zip", tmp_path / "cel2", 0)


def test_zip_odrzuca_dowiazanie(tmp_path: Path) -> None:
    sciezka = tmp_path / "a.zip"
    with zipfile.ZipFile(sciezka, "w") as zbior:
        info = zipfile.ZipInfo("link")
        info.external_attr = 0o120777 << 16
        zbior.writestr(info, "/etc/passwd")
    with pytest.raises(BladInstalacji, match="dowiązanie"):
        rozpakuj(sciezka, "zip", tmp_path / "cel", 0)
