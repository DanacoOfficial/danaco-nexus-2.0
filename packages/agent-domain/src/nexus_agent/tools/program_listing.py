# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/program_listing.py
# Responsibility:   Implements program_listing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wykaz programów serwera: dziedziny, drzewo i szukanie (narzędzie ``server_programs``)."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from pydantic import Field

from nexus_agent.programs import catalog as program_catalog
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    registry,
)

FILE_NAME = re.compile(r"^[\w\-. ]{1,100}$")


def _without_diacritics(text: str) -> str:
    """Tekst bez polskich znaków i wielkich liter — katalog serwera pisany jest bez ogonków."""
    text = text.lower().replace("ł", "l")
    return "".join(
        char for char in unicodedata.normalize("NFKD", text) if not unicodedata.combining(char)
    )


def _core(word: str) -> str:
    """Słowo bez końcówki fleksyjnej: „nuty” trafia w „nut”, „zdjęcia” w „zdjec”."""
    if len(word) >= 7:
        return word[:-2]
    if len(word) >= 4:
        return word[:-1]
    return word


class ListInput(ToolInput):
    area: str = Field(
        "",
        max_length=40,
        description="Dziedzina do otwarcia (klucz z drzewa dziedzin, np. dzwiek, wideo, \
dokumenty): "
        "wszystkie jej programy z krótkim opisem. Puste razem z szukaj — drzewo dziedzin.",
    )
    search: str = Field(
        "",
        max_length=120,
        description="Nazwa programu albo zadanie, np. 'nuty', 'midi', 'raw', 'hdr', 'pdf', 'cad', \
'napisy' — "
        "programy z krótkim opisem i dziedziną.",
    )
    limit: int = Field(25, ge=1, le=80, description="Ile pozycji zwrócić przy szukaniu.")


def _position(entry: dict[str, Any]) -> dict[str, str]:
    return {"program": entry["polecenie"], "opis": program_catalog.short_description(entry)}


def _area_listing(area: str, name: str, areas: dict[str, tuple[str, int]]) -> ToolResult:
    """Funkcja zwraca programy jednej dziedziny z krótkimi opisami."""
    if area not in areas:
        raise ToolError(f"Nie ma dziedziny „{name}”. Dziedziny: {', '.join(areas)}.")
    description, _count = areas[area]
    programs = [
        {"program": program, "opis": short}
        for program, short in program_catalog.areas_programs(area)
    ]
    return ToolResult(
        {"dziedzina": area, "opis": description, "programow": len(programs), "programy": programs},
        f"Dziedzina {area}: {len(programs)} programów",
    )


def _area_tree(areas: dict[str, tuple[str, int]], program_count: int) -> ToolResult:
    """Funkcja zwraca drzewo dziedzin z liczbą programów (odpowiedź na wywołanie bez parametrów)."""
    tree = {
        key: {"opis": description, "programow": count}
        for key, (description, count) in areas.items()
    }
    return ToolResult(
        {
            "programow": program_count,
            "dziedziny": tree,
            "wskazowka": "Otwórz dziedzinę polem dziedzina.",
        },
        f"Programy serwera: {program_count} w {len(tree)} dziedzinach",
    )


def _search(entries: list[dict[str, Any]], phrase: str, args: ListInput) -> ToolResult:
    """Szukanie po nazwie, opisie i „kiedy używać”; nazwa równa frazie ma pierwszeństwo."""
    cores = [_core(word) for word in re.split(r"[\s,;]+", phrase) if word]
    hits: list[tuple[int, dict[str, Any]]] = []
    for entry in entries:
        name = _without_diacritics(entry["polecenie"])
        content = _without_diacritics(
            " ".join(
                [
                    program_catalog.short_description(entry),
                    entry.get("do_czego", ""),
                    " ".join(entry.get("kiedy_uzywac") or []),
                ]
            )
        )
        points = 10 * (name == phrase) + sum(
            3 * (core in name) + (core in content) for core in cores
        )
        if points:
            hits.append((points, entry))
    hits.sort(key=lambda para: (-para[0], para[1]["polecenie"].lower()))
    result = [
        {**_position(entry), "dziedzina": entry["dzial"]} for _points, entry in hits[: args.limit]
    ]
    return ToolResult(
        {"szukaj": args.search, "znalezione": len(hits), "programy": result},
        f"Programy serwera: „{args.search}” — {len(hits)} pozycji",
    )


@registry.register(
    "server_programs",
    """Katalog programów serwera – ponad 500 pozycji w dziedzinach: grafika i zdjęcia, dźwięk i \
muzyka,
nuty i MIDI, wideo, 3D i CAD, dokumenty, druk, OCR, dane, kod. Z polem dziedzina otwiera dziedzinę:
wszystkie jej programy z krótkim opisem. Z polem szukaj wyszukuje programy po nazwie albo zadaniu
we wszystkich dziedzinach. Bez pól podaje drzewo dziedzin z opisem zawartości. Opis szczegółowy
programu i sposób wywołania daje program_instrukcja — obowiązkowo przed pierwszym użyciem programu
w zadaniu.""",
    ListInput,
)
def server_programs(ctx: ToolContext, args: ListInput) -> ToolResult:
    try:
        areas = program_catalog.areas()
        entries = [
            w
            for w in program_catalog.directory_entries()
            if program_catalog.visible(w["polecenie"])
        ]
    except FileNotFoundError as error:
        raise ToolError("Katalog programów serwera jest niedostępny.") from error
    area = args.area.strip().lower()
    if area:
        return _area_listing(area, args.area, areas)
    phrase = _without_diacritics(args.search.strip())
    if not phrase:
        return _area_tree(areas, len(entries))
    return _search(entries, phrase, args)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
