# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_program_commands.py
# Responsibility:   Implements test_program_commands.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Polecenie ``agent-programs``: programy serwera i ich opisy wprost z rejestru.

Zastępuje osobny plik spisu (dawny ``INDEKS.md``): opis, ścieżka, wywołanie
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


@pytest.fixture
def directory(tmp_path: Path) -> dict[str, str]:
    """Funkcja tworzy rejestr z trzema programami (jeden bez pliku na dysku) i indeks skilli z
    instrukcją jednego."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    for name in ("pdftk", "ffmpeg9"):
        (bin_ / name).write_text("#!/bin/sh\n", encoding="utf-8")
    registry = tmp_path / "rejestr"
    registry.mkdir()
    (registry / "dokumenty.json").write_text(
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
    skills = tmp_path / "skille"
    (skills / "ffmpeg-9").mkdir(parents=True)
    (skills / "ffmpeg-9" / "SKILL.md").write_text("---\nname: ffmpeg-9\n---\n", encoding="utf-8")
    (skills / "indeks.json").write_text(
        json.dumps({"wersja": 1, "skille": {"ffmpeg-9": {"polecenia": ["ffmpeg9"]}}}),
        encoding="utf-8",
    )
    return {"DANACO_REJESTR_PROGRAMOW": str(registry), "DANACO_SKILLE_PROGRAMOW": str(skills)}


def start(srodowisko: dict[str, str], *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "nexus_agent.programs.listing", *arguments],
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, **srodowisko},
    )


def test_without_arguments_lists_sections_and_program_count_on_disk(
    directory: dict[str, str],
) -> None:
    result = start(directory)
    assert result.returncode == 0, result.stderr
    assert "Programy serwera Danaco: 2" in result.stdout, "wpis bez pliku na dysku się nie liczy"
    assert "Dane i dokumenty" in result.stdout and "Grafika, audio, wideo" in result.stdout


def test_search_by_description_without_polish_characters(directory: dict[str, str]) -> None:
    result = start(directory, "laczenie")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("pdftk")
    assert "ffmpeg9" not in result.stdout
    assert "usuniety" not in start(directory, "dysku").stdout


def test_search_matches_all_words_of_phrase(directory: dict[str, str]) -> None:
    """Frazy nie ma w całości w żadnym polu — trafia wpis, w którym jest każde jej słowo."""
    result = start(directory, "scalenie", "pdf")
    assert result.returncode == 0, result.stderr
    assert [row.split()[0] for row in result.stdout.splitlines()] == ["pdftk"]
    separated = start(directory, "scalenie", "av1")
    assert separated.returncode == 1, "słowa z dwóch różnych wpisów to brak trafienia"


def test_typo_suggests_similar_name(directory: dict[str, str]) -> None:
    full = start(directory, "-p", "pdftc")
    assert full.returncode == 1
    assert "pdftk" in full.stderr
    searching = start(directory, "pdftc")
    assert searching.returncode == 1
    assert "Podobne nazwy" in searching.stderr and "pdftk" in searching.stderr


def test_option_without_argument_exits_with_code_2(directory: dict[str, str]) -> None:
    assert start(directory, "-p").returncode == 2
    assert start(directory, "-d").returncode == 2


def test_full_entry_with_instructions_from_skill(directory: dict[str, str]) -> None:
    result = start(directory, "-p", "ffmpeg9")
    assert result.returncode == 0, result.stderr
    assert "ffmpeg9" in result.stdout and "FFmpeg 9.0" in result.stdout
    assert "kodowanie AV1" in result.stdout
    assert (
        str(Path(directory["DANACO_SKILLE_PROGRAMOW"]) / "ffmpeg-9" / "SKILL.md") in result.stdout
    )
    pdftk = start(directory, "-p", "pdftk")
    assert "pdftk a.pdf b.pdf cat output c.pdf" in pdftk.stdout
    assert "instrukcja:" not in pdftk.stdout, "program bez skilla nie dostaje wiersza instrukcji"


def test_unknown_program_and_section_exit_with_code_1(directory: dict[str, str]) -> None:
    missing = start(directory, "-p", "pdf")
    assert missing.returncode == 1
    assert "Nie ma programu" in missing.stderr and "pdftk" in missing.stderr, "podpowiada podobne"
    assert start(directory, "-d", "nie-ma").returncode == 1
    assert start(directory, "zupelnie-nic").returncode == 1


def test_section_lists_its_programs(directory: dict[str, str]) -> None:
    result = start(directory, "-d", "grafika")
    assert result.returncode == 0, result.stderr
    assert len(result.stdout.splitlines()) == 1
    assert result.stdout.startswith("ffmpeg9")


def test_resources_only_directories_present_on_disk(
    directory: dict[str, str], tmp_path: Path
) -> None:
    """Zasoby leżą w ``zasoby/`` (przeniesienie 28.09) — wykaz nie pokazuje katalogów, których nie
    ma."""
    programs = tmp_path / "programy"
    (programs / "modele").mkdir(parents=True)
    (programs / "zasoby" / "kroje").mkdir(parents=True)
    result = start({**directory, "DANACO_PROGRAMY": str(programs)}, "-z")
    assert result.returncode == 0, result.stderr
    assert [row.split()[0] for row in result.stdout.splitlines()] == [
        str(programs / "modele"),
        str(programs / "zasoby" / "kroje"),
    ]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
