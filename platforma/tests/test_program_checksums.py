# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kontrola sum programów: zgodność znacznika i plików z `programs.lock.json`."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import server.program_checksums as sumy
from archives import wpis_blokady, zapisz_blokade, zrob_tar
from server import install
from server.programs import wczytaj_blokade

PLIKI = {"prog-1/bin/prog": b"#!/bin/sh\n", "prog-1/README": b"opis"}


@pytest.fixture
def stan(tmp_path: Path) -> tuple[Path, Path]:
    """Zainstalowany program `prog`: (plik blokady, korzeń programów)."""
    archiwum = zrob_tar(tmp_path / "a.tar.gz", PLIKI)
    blokada = zapisz_blokade(tmp_path / "b.json", [wpis_blokady("prog", archiwum)])
    korzen = tmp_path / "uslugi"
    install.zainstaluj_program(wczytaj_blokade(blokada, korzen)["prog"], archiwum)
    return blokada, korzen


def wynik(stan: tuple[Path, Path]) -> sumy.WynikKontroli:
    return sumy.sprawdz_wszystkie(wczytaj_blokade(*stan))


def test_zgodny_program_przechodzi(stan: tuple[Path, Path]) -> None:
    kontrola = wynik(stan)
    assert kontrola.ok
    assert kontrola.zgodne == ["prog"]


def test_niezainstalowany_program_nie_jest_bledem(tmp_path: Path) -> None:
    archiwum = zrob_tar(tmp_path / "a.tar.gz", PLIKI)
    blokada = zapisz_blokade(tmp_path / "b.json", [wpis_blokady("prog", archiwum)])
    kontrola = sumy.sprawdz_wszystkie(wczytaj_blokade(blokada, tmp_path / "uslugi"))
    assert kontrola.ok
    assert kontrola.niezainstalowane == ["prog"]


def test_zmieniony_plik_jest_wykryty(stan: tuple[Path, Path]) -> None:
    (stan[1] / "prog/1.0.0/bin/prog").write_bytes(b"#!/bin/sh\necho zmiana\n")
    assert wynik(stan).rozbiezne["prog"] == ["zmieniony plik bin/prog"]


def test_brakujacy_i_obcy_plik_sa_wykryte(stan: tuple[Path, Path]) -> None:
    katalog = stan[1] / "prog/1.0.0"
    (katalog / "README").unlink()
    (katalog / "obcy").write_bytes(b"x")
    assert wynik(stan).rozbiezne["prog"] == ["brak pliku README", "obcy plik obcy"]


def test_zamienione_dowiazanie_jest_wykryte(tmp_path: Path) -> None:
    archiwum = zrob_tar(tmp_path / "a.tar.gz", {"prog-1/a": b"1"})
    blokada = zapisz_blokade(tmp_path / "b.json", [wpis_blokady("prog", archiwum)])
    korzen = tmp_path / "uslugi"
    program = wczytaj_blokade(blokada, korzen)["prog"]
    install.zainstaluj_program(program, archiwum)
    (program.katalog / "a").unlink()
    (program.katalog / "a").symlink_to("/etc/passwd")
    assert sumy.sprawdz_program(program) == ["zmieniony plik a"]


def test_suma_archiwum_w_znaczniku_inna_niz_w_blokadzie(stan: tuple[Path, Path]) -> None:
    znacznik = stan[1] / "prog/1.0.0" / sumy.ZNACZNIK
    dane = json.loads(znacznik.read_text(encoding="utf-8"))
    dane["sha256_archiwum"] = "0" * 64
    znacznik.write_text(json.dumps(dane), encoding="utf-8")
    assert "suma archiwum" in wynik(stan).rozbiezne["prog"][0]


def test_brak_znacznika_i_uszkodzony_znacznik(stan: tuple[Path, Path]) -> None:
    znacznik = stan[1] / "prog/1.0.0" / sumy.ZNACZNIK
    znacznik.write_text('{"sha256_archiwum": "' + wynik_sumy(stan) + '"}', encoding="utf-8")
    assert wynik(stan).rozbiezne["prog"] == ["znacznik bez spisu plików"]
    znacznik.unlink()
    assert "brak znacznika" in wynik(stan).rozbiezne["prog"][0]


def wynik_sumy(stan: tuple[Path, Path]) -> str:
    return wczytaj_blokade(*stan)["prog"].sha256


def test_polecenie_zwraca_kod_i_ok(
    stan: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    argumenty = ["--blokada", str(stan[0]), "--korzen", str(stan[1])]
    assert sumy.main(argumenty) == 0
    assert "OK" in capsys.readouterr().out
    (stan[1] / "prog/1.0.0/README").write_bytes(b"zmiana")
    assert sumy.main(argumenty) == 1
    assert "BŁĄD prog" in capsys.readouterr().err


def test_polecenie_zglasza_zla_blokade(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    plik = tmp_path / "b.json"
    plik.write_text("{", encoding="utf-8")
    assert sumy.main(["--blokada", str(plik)]) == 2
    assert "sumy programów" in capsys.readouterr().err
