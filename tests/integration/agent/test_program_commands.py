"""Polecenie ``programy`` (``deploy/serwer/programy``): programy serwera i ich opisy wprost z rejestru.

Zastępuje osobny plik spisu (dawny ``/danaco/programy/INDEKS.md``): opis, ścieżka, wywołanie
i instrukcja programu przychodzą z rejestru w chwili pytania, więc nie rozjeżdżają się z katalogiem.
Test puszcza polecenie na rejestrze i indeksie skilli zbudowanych w katalogu tymczasowym.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

POLECENIE = Path(__file__).resolve().parents[2] / "deploy" / "serwer" / "programy"


@pytest.fixture
def katalog(tmp_path: Path) -> dict[str, str]:
    """Rejestr z trzema programami (jeden bez pliku na dysku) i indeks skilli z instrukcją jednego."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    for nazwa in ("pdftk", "ffmpeg9"):
        (bin_ / nazwa).write_text("#!/bin/sh\n", encoding="utf-8")
    rejestr = tmp_path / "rejestr"
    rejestr.mkdir()
    (rejestr / "dokumenty.json").write_text(
        json.dumps(
            {
                "narzedzia": [
                    {
                        "polecenie": "pdftk",
                        "sciezka": str(bin_ / "pdftk"),
                        "kategoria": "dane",
                        "do_czego": "Łączenie, dzielenie i obracanie stron PDF.",
                        "kiedy_uzywac": ["scalenie kilku PDF w jeden"],
                        "wywolanie": "pdftk a.pdf b.pdf cat output c.pdf",
                    },
                    {
                        "polecenie": "ffmpeg9",
                        "sciezka": str(bin_ / "ffmpeg9"),
                        "kategoria": "grafika",
                        "do_czego": "FFmpeg 9.0: SVT-AV1, tekst na obrazie.",
                        "kiedy_uzywac": ["kodowanie AV1"],
                    },
                    {
                        "polecenie": "usuniety",
                        "sciezka": str(bin_ / "usuniety"),
                        "kategoria": "dane",
                        "do_czego": "Program, którego nie ma już na dysku.",
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    skille = tmp_path / "skille"
    (skille / "ffmpeg-9").mkdir(parents=True)
    (skille / "ffmpeg-9" / "SKILL.md").write_text("---\nname: ffmpeg-9\n---\n", encoding="utf-8")
    (skille / "indeks.json").write_text(
        json.dumps({"wersja": 1, "skille": {"ffmpeg-9": {"polecenia": ["ffmpeg9"]}}}), encoding="utf-8"
    )
    return {"DANACO_REJESTR_PROGRAMOW": str(rejestr), "DANACO_SKILLE_PROGRAMOW": str(skille)}


def uruchom(srodowisko: dict[str, str], *argumenty: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(POLECENIE), *argumenty],
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, **srodowisko},
    )


def test_bez_argumentow_dzialy_i_liczba_programow_na_dysku(katalog: dict[str, str]) -> None:
    wynik = uruchom(katalog)
    assert wynik.returncode == 0, wynik.stderr
    assert "Programy serwera Danaco: 2" in wynik.stdout, "wpis bez pliku na dysku się nie liczy"
    assert "Dane i dokumenty" in wynik.stdout and "Grafika, audio, wideo" in wynik.stdout


def test_szukanie_po_opisie_bez_polskich_znakow(katalog: dict[str, str]) -> None:
    wynik = uruchom(katalog, "laczenie")
    assert wynik.returncode == 0, wynik.stderr
    assert wynik.stdout.startswith("pdftk")
    assert "ffmpeg9" not in wynik.stdout
    assert "usuniety" not in uruchom(katalog, "dysku").stdout


def test_pelny_wpis_z_instrukcja_ze_skilla(katalog: dict[str, str]) -> None:
    wynik = uruchom(katalog, "-p", "ffmpeg9")
    assert wynik.returncode == 0, wynik.stderr
    assert "ffmpeg9" in wynik.stdout and "FFmpeg 9.0" in wynik.stdout
    assert "kodowanie AV1" in wynik.stdout
    assert str(Path(katalog["DANACO_SKILLE_PROGRAMOW"]) / "ffmpeg-9" / "SKILL.md") in wynik.stdout
    pdftk = uruchom(katalog, "-p", "pdftk")
    assert "pdftk a.pdf b.pdf cat output c.pdf" in pdftk.stdout
    assert "instrukcja:" not in pdftk.stdout, "program bez skilla nie dostaje wiersza instrukcji"


def test_nieznany_program_i_dzial_koncza_sie_kodem_1(katalog: dict[str, str]) -> None:
    brak = uruchom(katalog, "-p", "pdf")
    assert brak.returncode == 1
    assert "Nie ma programu" in brak.stderr and "pdftk" in brak.stderr, "podpowiada podobne"
    assert uruchom(katalog, "-d", "nie-ma").returncode == 1
    assert uruchom(katalog, "zupelnie-nic").returncode == 1


def test_dzial_wypisuje_jego_programy(katalog: dict[str, str]) -> None:
    wynik = uruchom(katalog, "-d", "grafika")
    assert wynik.returncode == 0, wynik.stderr
    assert len(wynik.stdout.splitlines()) == 1
    assert wynik.stdout.startswith("ffmpeg9")
