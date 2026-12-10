# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/programs/test_catalog_formats.py
# Responsibility:   Implements test_catalog_formats.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Katalog programów serwera: obecny format rejestru i wykazu maszyn, dawny format i układ katalogów.

Katalog serwera przeszedł z nazw polskich (``katalog/rejestr``, ``narzedzia``, ``polecenie``,
``maszyny.json``, ``zasoby/``, ``kod/``) na angielskie. Testy na katalogu tymczasowym sprawdzają
oba formaty, a test na prawdziwym katalogu serwera (pomijany, gdy go nie ma) sprawdza, że agent
widzi programy i że każdy katalog z układu ``paths.LAYOUT`` istnieje.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus_agent.programs import catalog, machine_catalog
from nexus_agent.programs import paths as program_paths

SERVER_REGISTRY = Path("/danaco-nexus/danaco-programs/catalog/registry")


def _registry(
    tmp_path: Path, data: dict[str, object], categories: str = "categories.json"
) -> Path:
    registry = tmp_path / "catalog" / "registry"
    registry.mkdir(parents=True)
    (registry / "audio.json").write_text(json.dumps(data), encoding="utf-8")
    (registry.parent / categories).write_text(
        json.dumps({"audio": "Dźwięk i mowa.", "3d": "Modele 3D."}), encoding="utf-8"
    )
    return registry


def _program(tmp_path: Path, name: str) -> str:
    path = tmp_path / "bin" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")
    path.chmod(0o755)
    return str(path)


def test_current_registry_format(tmp_path: Path) -> None:
    registry = _registry(
        tmp_path,
        {
            "category": "audio",
            "tools": [
                {
                    "command": "sox",
                    "path": _program(tmp_path, "sox"),
                    "purpose": "Przetwarzanie dźwięku.",
                    "short_description": "Efekty i konwersja dźwięku.",
                    "detailed_description": "Pełny opis.",
                    "when_to_use": ["konwersja"],
                    "invocation": "sox in.wav out.mp3",
                    "aliases": ["soxi"],
                },
                {
                    "command": "blender",
                    "path": _program(tmp_path, "blender"),
                    "category": "3d",
                },
                {"command": "missing", "path": str(tmp_path / "bin" / "none")},
            ],
        },
    )
    entries = {
        entry["polecenie"]: entry for entry in catalog.directory_entries(registry)
    }
    assert set(entries) == {"sox", "blender"}
    assert entries["sox"]["dzial"] == "audio" and entries["blender"]["dzial"] == "3d"
    assert entries["sox"]["wywolanie"] == "sox in.wav out.mp3"
    assert entries["sox"]["opis_szczegolowy"] == "Pełny opis."
    assert catalog.short_description(entries["sox"]) == "Efekty i konwersja dźwięku."
    assert catalog.areas(registry) == {
        "audio": ("Dźwięk i mowa.", 1),
        "3d": ("Modele 3D.", 1),
    }
    assert catalog.areas_programs("audio", registry) == [
        ("sox", "Efekty i konwersja dźwięku.")
    ]
    assert set(catalog.agent_programs(registry)) >= {"sox", "soxi", "blender"}


def test_previous_registry_format_still_reads(tmp_path: Path) -> None:
    registry = _registry(
        tmp_path,
        {
            "dzial": "audio",
            "narzedzia": [
                {
                    "polecenie": "sox",
                    "sciezka": _program(tmp_path, "sox"),
                    "do_czego": "Dźwięk.",
                }
            ],
        },
        categories="dzialy.json",
    )
    assert catalog.server_directory(registry) == {"sox": "audio"}
    assert catalog.areas(registry) == {"audio": ("Dźwięk i mowa.", 1)}
    assert (
        catalog.normalized_entry({"polecenie": "a", "command": "b"})["polecenie"] == "a"
    )
    assert catalog.registry_tools({"tools": "broken"}) == []


def test_current_machine_catalog_format(tmp_path: Path) -> None:
    file = tmp_path / "vms.json"
    file.write_text(
        json.dumps(
            {
                "vms": {
                    "linux": {
                        "system": "Debian 13",
                        "description": "Budowa i testy.",
                        "skill": "maszyna-linux",
                        "slots": 2,
                        "resources": {"ram": "16G"},
                        "permissions": "sudo bez hasła",
                        "limits": {
                            "command_max_s": 7200,
                            "upload_max_mb": 2048,
                            "results_max_mb": 1024,
                            "program_max_mb": 4096,
                        },
                        "role_limits": {
                            "nexus": {"session_max_s": 7200, "idle_s": 900},
                            "staging": {"session_max_s": 3600, "idle_s": 600},
                        },
                        "template": {
                            "tools": "| program | stan |\n|---|---|\nnotatka administratora"
                        },
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    details = machine_catalog.machine_list("linux", file)
    assert details is not None
    assert (
        details["opis"] == "Budowa i testy."
        and details["maszyn"] == 2
        and details["pamiec"] == "16G"
    )
    assert details["uprawnienia"] == "sudo bez hasła"
    assert (
        details["limity"]["polecenie"] == "2 h"
        and details["limity"]["wyniki_mb"] == 1024
    )
    assert details["limity"]["sesja_produkcja"] == "2 h, bezczynność 15 min"
    assert details["limity"]["sesja_przedsionek"] == "1 h, bezczynność 10 min"
    assert details["programy_w_systemie"] == "| program | stan |\n|---|---|"
    assert (
        "- linux — Debian 13, 2 maszyny: Budowa i testy."
        in machine_catalog.machine_for_instructions(file)
    )
    assert machine_catalog.instructions_zone("maszyna-linux", file) == "linux"


def test_area_description_for_agent() -> None:
    server = (
        "Dźwięk, mowa i muzyka. Obowiązkowo użyj tych programów do lektora, transkrypcji. "
        "Najpierw pobierz wykaz programów dziedziny narzędziem list i otwórz describe wybranego "
        "programu."
    )
    assert catalog.agent_area_description(server) == (
        "Dźwięk, mowa i muzyka. Programy do lektora, transkrypcji."
    )
    assert catalog.agent_area_description("Własne. Obowiązkowo użyj ich do ikon.") == (
        "Własne. Programy do ikon."
    )
    long = (
        "Grafika. Programy do "
        + ", ".join(f"pozycja{number}" for number in range(60))
        + "."
    )
    short = catalog.agent_area_description(long)
    assert len(short) <= catalog.AREA_DESCRIPTION_LIMIT + 2 and short.endswith(" …")
    assert short.removesuffix(" …").split(", ")[-1].startswith("pozycja")


@pytest.mark.skipif(
    not SERVER_REGISTRY.is_dir(), reason="brak katalogu programów serwera"
)
def test_server_catalog_is_visible_to_agent() -> None:
    assert len(catalog.directory_entries()) > 100
    assert len(catalog.areas()) >= 10
    assert catalog.skills() is not None
    assert machine_catalog.machine()
    missing = [
        position
        for position, relative in program_paths.LAYOUT.items()
        if not relative.startswith("/")
        and not program_paths.program_directory(position).exists()
    ]
    assert missing == []


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
