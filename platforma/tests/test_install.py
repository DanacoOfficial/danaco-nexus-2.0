# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Instalator programów: suma przed rozpakowaniem, instalacja atomowa, ponowne uruchomienie."""

from __future__ import annotations

import io
import subprocess
import sys
import urllib.request
from pathlib import Path
from urllib.error import URLError

import pytest

from archives import wpis_blokady, zapisz_blokade, zrob_tar
from paths import KORZEN
from server import install
from server.errors import KOD_ARGUMENTY, KOD_SUMA, BladInstalacji, BladSumy
from server.program_checksums import ZNACZNIK, wczytaj_znacznik
from server.programs import Program, wczytaj_blokade

PLIKI = {"prog-1/bin/prog": b"#!/bin/sh\n", "prog-1/README": b"opis"}


def przygotuj(tmp_path: Path, **zmiany: object) -> tuple[Path, Path, Path]:
    archiwum = zrob_tar(tmp_path / "a.tar.gz", PLIKI, ("prog-1/bin/prog",))
    blokada = zapisz_blokade(tmp_path / "b.json", [wpis_blokady("prog", archiwum, **zmiany)])
    return archiwum, blokada, tmp_path / "uslugi"


def argumenty(blokada: Path, korzen: Path, archiwum: Path | None = None) -> list[str]:
    wynik = ["programy", "--blokada", str(blokada), "--korzen", str(korzen)]
    return wynik + ([] if archiwum is None else ["--archiwum", f"prog={archiwum}"])


def test_instalacja_z_lokalnego_archiwum(tmp_path: Path) -> None:
    archiwum, blokada, korzen = przygotuj(tmp_path)
    assert install.main(argumenty(blokada, korzen, archiwum)) == 0
    katalog = korzen / "prog" / "1.0.0"
    assert (katalog / "README").read_bytes() == b"opis"
    assert (katalog / "bin/prog").stat().st_mode & 0o111
    znacznik = wczytaj_znacznik(katalog)
    assert znacznik is not None
    assert znacznik["sha256_archiwum"] == wczytaj_blokade(blokada, korzen)["prog"].sha256
    assert set(znacznik["pliki"]) == {"README", "bin/prog"}
    assert [p.name for p in (korzen / "prog").iterdir()] == ["1.0.0"]


def test_ponowna_instalacja_nic_nie_zmienia(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    archiwum, blokada, korzen = przygotuj(tmp_path)
    install.main(argumenty(blokada, korzen, archiwum))
    capsys.readouterr()
    assert install.main(argumenty(blokada, korzen, archiwum)) == 0
    assert "bez zmian" in capsys.readouterr().out


def test_zmieniony_zainstalowany_plik_blokuje_ponowna_instalacje(tmp_path: Path) -> None:
    archiwum, blokada, korzen = przygotuj(tmp_path)
    install.main(argumenty(blokada, korzen, archiwum))
    (korzen / "prog/1.0.0/README").write_bytes(b"zmiana")
    with pytest.raises(BladInstalacji, match="niezgodny"):
        install.zainstaluj_program(wczytaj_blokade(blokada, korzen)["prog"], archiwum)


def test_zla_suma_odmawia_przed_rozpakowaniem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    archiwum, blokada, korzen = przygotuj(tmp_path, sha256="0" * 64)
    wywolano = []
    monkeypatch.setattr(install, "rozpakuj", lambda *a: wywolano.append(a))
    assert install.main(argumenty(blokada, korzen, archiwum)) == KOD_SUMA
    assert wywolano == []
    assert not (korzen / "prog" / "1.0.0").exists()
    assert list((korzen / "prog").iterdir()) == []


def test_zly_rozmiar_odmawia_przed_rozpakowaniem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    archiwum, blokada, korzen = przygotuj(tmp_path, rozmiar=1)
    monkeypatch.setattr(install, "rozpakuj", lambda *a: pytest.fail("rozpakowano"))
    assert install.main(argumenty(blokada, korzen, archiwum)) == KOD_SUMA


def test_pobranie_jest_sprawdzane_ta_sama_suma(tmp_path: Path) -> None:
    archiwum, blokada, korzen = przygotuj(tmp_path)
    program = wczytaj_blokade(blokada, korzen)["prog"]

    def podmieniony(_program: object, cel: Path) -> None:
        cel.write_bytes(b"inna tresc")

    with pytest.raises(BladSumy):
        install.zainstaluj_program(program, None, podmieniony)
    assert not program.katalog.exists()

    def prawdziwy(_program: object, cel: Path) -> None:
        cel.write_bytes(archiwum.read_bytes())

    assert install.zainstaluj_program(program, None, prawdziwy) is True


def test_plik_wykonywalny_jest_kopiowany_z_prawem_wykonania(tmp_path: Path) -> None:
    plik = tmp_path / "frankenphp-linux"
    plik.write_bytes(b"\x7fELF")
    wpis = wpis_blokady(
        "frankenphp", plik, format="plik", pomin_poziomy=0, nazwa_pliku="frankenphp"
    )
    blokada = zapisz_blokade(tmp_path / "b.json", [wpis])
    korzen = tmp_path / "uslugi"
    assert (
        install.main(
            [
                "programy",
                "--blokada",
                str(blokada),
                "--korzen",
                str(korzen),
                "--archiwum",
                f"frankenphp={plik}",
            ]
        )
        == 0
    )
    assert (korzen / "frankenphp/1.0.0/frankenphp").stat().st_mode & 0o111


def test_program_spoza_blokady(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, blokada, korzen = przygotuj(tmp_path)
    assert install.main([*argumenty(blokada, korzen), "nieznany"]) == KOD_ARGUMENTY
    assert "spoza blokady" in capsys.readouterr().err


def test_bledne_wskazanie_archiwum(tmp_path: Path) -> None:
    _, blokada, korzen = przygotuj(tmp_path)
    assert (
        install.main([*argumenty(blokada, korzen), "--archiwum", "bez-znaku-rownosci"])
        == KOD_ARGUMENTY
    )


def test_polecenie_z_powloki_zwraca_kod_sumy(tmp_path: Path) -> None:
    """To samo co kryterium planu: podmienione archiwum → kod ≠ 0 z procesu `python -m`."""
    archiwum, blokada, korzen = przygotuj(tmp_path, sha256="1" * 64)
    wynik = subprocess.run(
        [sys.executable, "-m", "server.install", *argumenty(blokada, korzen, archiwum)],
        capture_output=True, text=True, cwd=KORZEN / "apps", check=False,
    )  # fmt: skip
    assert wynik.returncode == KOD_SUMA
    assert not (korzen / "prog" / "1.0.0").exists()
    assert ZNACZNIK not in wynik.stdout


class OtwieraczProbny:
    def __init__(self, tresc: bytes | Exception) -> None:
        self.tresc = tresc

    def open(self, _zadanie: object, timeout: int) -> io.BytesIO:
        assert timeout > 0
        if isinstance(self.tresc, Exception):
            raise self.tresc
        return io.BytesIO(self.tresc)


def program_do_pobrania(tmp_path: Path, **zmiany: object) -> Program:
    archiwum, blokada, korzen = przygotuj(tmp_path, **zmiany)
    program = wczytaj_blokade(blokada, korzen)["prog"]
    assert archiwum.stat().st_size == program.rozmiar or "rozmiar" in zmiany
    return program


def test_pobranie_zapisuje_odpowiedz(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    program = program_do_pobrania(tmp_path)
    tresc = (tmp_path / "a.tar.gz").read_bytes()
    monkeypatch.setattr(install.urllib.request, "build_opener", lambda *_a: OtwieraczProbny(tresc))
    cel = tmp_path / "pobrane"
    install._pobierz(program, cel)
    assert cel.read_bytes() == tresc


def test_pobranie_wiekszego_niz_w_blokadzie_jest_przerywane(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    program = program_do_pobrania(tmp_path, rozmiar=10)
    monkeypatch.setattr(
        install.urllib.request, "build_opener", lambda *_a: OtwieraczProbny(b"x" * 11)
    )
    with pytest.raises(BladSumy, match="większe"):
        install._pobierz(program, tmp_path / "pobrane")


def test_blad_sieci_jest_bledem_instalacji(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    program = program_do_pobrania(tmp_path)
    blad = OtwieraczProbny(URLError("brak połączenia"))
    monkeypatch.setattr(install.urllib.request, "build_opener", lambda *_a: blad)
    with pytest.raises(BladInstalacji, match="pobieranie nie powiodło się"):
        install._pobierz(program, tmp_path / "pobrane")


def test_przekierowanie_poza_https_jest_odrzucane() -> None:
    obsluga = install._TylkoHttps()
    zadanie = urllib.request.Request("https://example.invalid/a")
    with pytest.raises(BladInstalacji, match="poza HTTPS"):
        obsluga.redirect_request(
            zadanie, io.BytesIO(), 302, "Found", {}, "http://example.invalid/b"
        )
    nowe = obsluga.redirect_request(
        zadanie, io.BytesIO(), 302, "Found", {}, "https://example.invalid/b"
    )
    assert nowe is not None
    assert nowe.full_url == "https://example.invalid/b"
