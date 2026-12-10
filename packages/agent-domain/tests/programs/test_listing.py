# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/programs/test_listing.py
# Responsibility:   Implements test_listing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Polecenie ``agent-programs``: rejestr, wyszukiwanie, działy, pełny wpis i zasoby."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus_agent.programs import listing


@pytest.fixture
def registry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    programs = tmp_path / "programs"
    registry_dir = tmp_path / "registry"
    skills = tmp_path / "skills"
    for directory in (
        programs / "bin",
        registry_dir,
        skills / "pdf",
        programs / "modele",
    ):
        directory.mkdir(parents=True)
    tools = {}
    for name in ("pdftotext", "ffmpeg", "łącznik"):
        tools[name] = programs / "bin" / name
        tools[name].write_text("", encoding="utf-8")
    entries = [
        {
            "polecenie": "pdftotext",
            "sciezka": str(tools["pdftotext"]),
            "kategoria": "dane",
            "do_czego": "tekst z pliku PDF",
            "kiedy_uzywac": ["wyciąganie treści dokumentu"],
            "kiedy_NIE_uzywac": ["skany bez warstwy tekstu"],
            "wywolanie": "pdftotext plik.pdf -",
        },
        {
            "polecenie": "ffmpeg",
            "sciezka": str(tools["ffmpeg"]),
            "kategoria": "grafika",
            "do_czego": "kodowanie wideo i dźwięku",
            "kiedy_uzywac": "konwersja nagrań",
        },
        {
            "polecenie": "Łącznik",
            "sciezka": str(tools["łącznik"]),
            "kategoria": "inne",
            "do_czego": "łączy pliki",
        },
        {
            "polecenie": "brakujacy",
            "sciezka": str(programs / "bin" / "none"),
            "kategoria": "dane",
        },
    ]
    (registry_dir / "main.json").write_text(
        json.dumps({"narzedzia": entries}), encoding="utf-8"
    )
    (skills / "pdf" / "SKILL.md").write_text("# pdf", encoding="utf-8")
    (skills / "indeks.json").write_text(
        json.dumps({"skille": {"pdf": {"polecenia": ["pdftotext"]}, "missing": {}}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(listing, "PROGRAMS_DIR", str(programs))
    monkeypatch.setattr(listing, "REGISTRY_DIR", str(registry_dir))
    monkeypatch.setattr(listing, "SKILLS_DIR", str(skills))
    return skills


def test_registry_skips_missing_programs_and_maps_skills(registry: Path) -> None:
    names = [entry["polecenie"] for entry in listing.registry_entries()]
    assert names == ["pdftotext", "ffmpeg", "Łącznik"]
    assert listing.skill_files() == {"pdftotext": str(registry / "pdf" / "SKILL.md")}
    (registry / "indeks.json").write_text("{", encoding="utf-8")
    assert listing.skill_files() == {}


def test_search_ranks_by_name_description_and_words(registry: Path) -> None:
    entries = listing.registry_entries()
    assert listing.fold("Łącznik ŻÓŁW") == "lacznik zolw"
    assert [entry["polecenie"] for entry in listing.search(entries, "ffmpeg")] == [
        "ffmpeg"
    ]
    assert [entry["polecenie"] for entry in listing.search(entries, "plik")] == [
        "pdftotext",
        "Łącznik",
    ]
    assert [entry["polecenie"] for entry in listing.search(entries, "nagran")] == [
        "ffmpeg"
    ]
    assert [
        entry["polecenie"] for entry in listing.search(entries, "dokumentu pdf")
    ] == ["pdftotext"]
    assert listing.search(entries, "   ") == []
    assert [
        entry["polecenie"] for entry in listing.similar_names(entries, "ffmpg")
    ] == ["ffmpeg"]


def test_summary_help_and_resources(
    registry: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert listing.main([]) == 0
    out = capsys.readouterr().out
    assert (
        "Programy serwera Danaco: 3" in out
        and "Dane i dokumenty" in out
        and "SEO" not in out
    )
    assert listing.main(["--help"]) == 0
    assert "agent-programs -z" in capsys.readouterr().out
    assert listing.main(["-z"]) == 0
    assert (
        capsys.readouterr()
        .out.strip()
        .endswith(
            "modele AI według dziedzin (mowa, lektor, obraz, wideo, muzyka, tekst, 3D)"
        )
    )


def test_category_and_program(
    registry: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert listing.main(["-d", "dane"]) == 0
    assert capsys.readouterr().out.startswith("pdftotext")
    assert listing.main(["-d", "seo"]) == 1
    assert "Działy:" in capsys.readouterr().err
    assert listing.main(["-p"]) == 2
    assert "podaj nazwę programu" in capsys.readouterr().err

    assert listing.main(["-p", "PDFTOTEXT"]) == 0
    out = capsys.readouterr().out
    assert (
        "dział:         Dane i dokumenty" in out
        and "kiedy nie:" in out
        and "SKILL.md" in out
    )
    assert listing.main(["-p", "ffmpg"]) == 1
    assert "Podobne:" in capsys.readouterr().err


def test_search_command(registry: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert listing.main(["wideo"]) == 0
    assert capsys.readouterr().out.startswith("ffmpeg")
    assert listing.main(["ffmpg"]) == 1
    assert "Podobne nazwy:" in capsys.readouterr().err
    assert listing.main(["zupełnie", "obce"]) == 1
    assert "Podobne" not in capsys.readouterr().err


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
