# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/program_input.py
# Responsibility:   Implements program_input.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Parametry narzędzia ``run_program``."""

from __future__ import annotations

from pydantic import Field

from nexus_agent.tools.base import (
    ToolInput,
)


class StartInput(ToolInput):
    command: str = Field(
        min_length=1,
        max_length=200,
        description="Nazwa programu z dziedziny (server_programs), np. lilypond, darktable-cli, \
openscad, "
        "bash, środowisko Pythona, np. python-dzwiek, albo pełna ścieżka, np. "
        "/danaco-nexus/danaco-programs/dzwiek/python-dzwiek/srodowisko/bin/python.",
    )
    arguments: list[str] = Field(
        default_factory=list,
        max_length=300,
        description="Argumenty programu. Pliki podajesz samą nazwą — leżą w katalogu roboczym; \
tam też "
        "zapisuj wyniki (np. -o wynik.pdf).",
    )
    files: list[str] = Field(
        default_factory=list,
        max_length=50,
        description=(
            "Pliki użytkownika (file_id) kopiowane do katalogu roboczego pod swoimi nazwami."
        ),
    )
    text_files: dict[str, str] = Field(
        default_factory=dict,
        description="Pliki, które piszesz sam: nazwa → treść (źródło .ly, .scad, .csd, .typ, \
skrypt .sh "
        "albo .py, konfiguracja, dane). Razem do 200 000 znaków.",
    )
    limit_s: int = Field(600, ge=10, le=3600, description="Limit czasu w sekundach.")
    give_back: list[str] = Field(
        default_factory=list,
        max_length=20,
        description="Które wyniki oddać (wzorce nazw, np. '*.pdf'); puste = wszystkie nowe "
        "i zmienione pliki.",
    )
    as_zip: bool = Field(
        False,
        description=(
            "true = wszystkie wyniki w jednym archiwum ZIP (np. gdy program tworzy cały katalog)."
        ),
    )
    to_view: bool = Field(
        False,
        description="true = wyniki tylko do Twojego wglądu (podglądy obrazów w odpowiedzi \
narzędzia), "
        "bez zapisu w rozmowie: próby, kanały, maski pośrednie, mapy różnic.",
    )
    site: str = Field(
        "",
        max_length=64,
        description="Adres strony z modułu Strony (site_list). Szkic strony trafia do katalogu \
roboczego "
        "jako strona/, a pliki, które program zmieni, doda albo usunie, wracają do szkicu, gdy \
program "
        "zakończy się kodem 0 — przed tym zapisuje się wersja strony. Tak układasz stronę z \
szablonu, "
        "odchudzasz jej zdjęcia, robisz zrzut (chrome), audyt (lighthouse, pa11y na serwerze \
uruchomionym "
        "w tym samym skrypcie) i poprawiasz pliki hurtem.",
    )
    project: str = Field(
        "",
        max_length=64,
        description="Nazwa projektu z modułu Kod. Projekt jest widoczny w katalogu roboczym jako \
projekt/ "
        "tylko do odczytu — do kontroli jakości (semgrep, gitleaks, osv-scanner, ruff, typos…) "
        "i budowy do katalogu roboczego. Zmiany w projekcie robi się w trybie Kod.",
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
