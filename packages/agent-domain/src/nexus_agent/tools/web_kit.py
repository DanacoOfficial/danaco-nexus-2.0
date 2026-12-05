# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/web_kit.py
# Responsibility:   Implements web_kit.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Katalog stron: ponad tysiąc szablonów otwartych, biblioteki bloków i zestaw Danaco Web Kit.

Generatora stron tu nie ma, a szablony nie są modelowi narzucane: agent sam wybiera szablon
w kolekcji, ogląda go i układa stronę przez ``run_program`` z parametrem ``strona``. Moduł daje
katalog — z wyszukiwaniem po całej kolekcji, bo ponad tysiąc pozycji nie mieści się w jednym
wyniku — a materiał (motywy, sekcje, presety jako treść, szablony aplikacji) leży dalej
w bibliotece ``web`` programów serwera (``sciezki_programow``).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from pydantic import Field

from nexus_agent.programs.paths import program_path
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    registry,
)

KIT = program_path("web", "kit")
COLLECTION = program_path("web", "kolekcja")


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _directory_list(directory: Path) -> list[str]:
    if not directory.is_dir():
        return []
    return sorted(p.name for p in directory.iterdir() if p.is_dir() and not p.name.startswith("_"))


def _presets() -> list[dict[str, Any]]:
    """Presety branżowe z krótkim opisem z ``meta.json`` (gdy preset go ma)."""
    result: list[dict[str, Any]] = []
    for name in _directory_list(KIT / "presets"):
        meta = _read_json(KIT / "presets" / name / "meta.json") or {}
        result.append(
            {
                "preset": name,
                "opis": str(meta.get("opis") or meta.get("description") or ""),
                "motywy_zalecane": meta.get("motywy") or meta.get("themes") or [],
            }
        )
    return result


def _section_count() -> int:
    """Ile gotowych sekcji leży w bibliotece (pliki, nie rodziny)."""
    sections = KIT / "sections"
    return sum(1 for _ in sections.rglob("*.astro")) if sections.is_dir() else 0


def _sections(needle: str, limit: int) -> list[dict[str, Any]]:
    """Gotowe sekcje po nazwie i opisie — to, czym agent może obłożyć podstronę.

    Spis podaje nie tylko nazwy rodzin („hero”, „pricing”), lecz także nazwę i opis każdej
    ze stu kilkudziesięciu gotowych sekcji, więc agent może wskazać konkretną.
    Katalog bez składnika (``Section.astro``) pomijamy — taka pozycja obiecuje sekcję,
    której nie ma.
    """
    root = KIT / "sections"
    if not root.is_dir():
        return []
    result: list[dict[str, Any]] = []
    for component in sorted(root.glob("*/*/Section.astro")):
        directory = component.parent
        identifier = f"{directory.parent.name}/{directory.name}"
        meta = _read_json(directory / "meta.json") or {}
        description = str(meta.get("description") or meta.get("opis") or "")
        tagi = meta.get("tags") or []
        described = (
            f"{identifier} {meta.get('name') or ''} {description} {' '.join(map(str, tagi))}"
        )
        if needle and needle not in described.lower():
            continue
        result.append(
            {
                "id": identifier,
                "nazwa": meta.get("name") or directory.name,
                "opis": description[:200],
                "warianty": meta.get("variants") or [],
                "tagi": tagi,
            }
        )
        if len(result) >= limit:
            break
    return result


def _fonts() -> list[str]:
    """Kroje nagłówków zestawu (``kit/kroje``; pozostałe katalogi to starsze układy zestawu)."""
    for fonts in (KIT / "kroje", KIT / "core" / "kroje", KIT / "themes" / "_tools" / "kroje"):
        if not fonts.is_dir():
            continue
        # Kroje leżą jako pliki `Rodzina.woff2` (i `Rodzina-Italic.woff2`), dawniej jako katalogi.
        families = {
            file.name.split(".")[0].removesuffix("-Italic") for file in fonts.glob("*.woff2")
        }
        return sorted(families) or _directory_list(fonts)
    return []


def _collection() -> dict[str, Any]:
    """Stała wskazuje kolekcję szablonów i bibliotek bloków (projekty otwarte, każdy z licencją).

    Zbiorczy wykaz (``kolekcja.json``) bywa nieobecny — wtedy czytamy ``meta.json`` każdego
    szablonu. Bez tego narzędzie zgłaszało zero szablonów, choć na dysku leżało ich
    kilkadziesiąt, w tym kilkadziesiąt z gotową, zbudowaną witryną.
    """
    # Pierwszeństwo ma stan na dysku: zbiorczy wykaz bywa starszy od kolekcji (dochodzą
    # nowe szablony), a narzędzie ma mówić, co naprawdę da się dziś wziąć.
    positions: list[Any] = [
        meta
        for directory in sorted((COLLECTION / "szablony").glob("*/meta.json"))
        if isinstance(meta := _read_json(directory), dict)
    ]
    if not positions:
        data = _read_json(COLLECTION / "kolekcja.json") or _read_json(
            KIT / "catalog" / "kolekcja.json"
        )
        positions = data.get("templates") or [] if isinstance(data, dict) else []
    templates = [
        {
            "id": position.get("id"),
            "nazwa": position.get("nazwa"),
            "stos": position.get("stos"),
            "charakter": sorted(set(position.get("charakter") or []))
            if isinstance(position.get("charakter"), list)
            else position.get("charakter"),
            "licencja": position.get("licencja"),
            "liczba_stron": position.get("liczba_stron"),
            # Gotowa witryna = zbudowane pliki w ``witryna/``; reszta ma źródła do zbudowania.
            "gotowa_witryna": (
                COLLECTION / "szablony" / str(position.get("id")) / "witryna"
            ).is_dir(),
            "opis": str(position.get("opis") or "")[:200],
        }
        for position in positions
        if isinstance(position, dict)
    ]
    return {
        "szablony": templates,
        "biblioteki_blokow": _directory_list(COLLECTION / "bloki"),
    }


def _search_template(
    templates: list[dict[str, Any]], query: str, only_ready: bool, limit: int
) -> list[dict[str, Any]]:
    """Szablony pasujące do wszystkich słów zapytania; trafienie w nazwie waży więcej
    niż w opisie."""
    words = [word for word in re.split(r"[^\w]+", query.lower()) if word]
    results: list[tuple[int, dict[str, Any]]] = []
    for template in templates:
        if only_ready and not template.get("gotowa_witryna"):
            continue
        name = f"{template.get('id', '')} {template.get('nazwa', '')}".lower()
        rest = " ".join(
            str(part)
            for part in (template.get("opis"), template.get("stos"), template.get("charakter"))
            if part
        ).lower()
        if not all(word in name or word in rest for word in words):
            continue
        points = sum(3 if word in name else 1 for word in words)
        points += 1 if template.get("gotowa_witryna") else 0
        results.append((points, template))
    results.sort(key=lambda para: (-para[0], str(para[1].get("id", "")).lower()))
    return [template for _, template in results[:limit]]


class DirectoryInput(ToolInput):
    details: bool = Field(
        False,
        description="Dołącz szablony kolekcji (z licencjami) — pasujące do szukaj_szablonu albo \
pierwsze "
        "z listy; kolekcja ma ponad tysiąc pozycji, więc wynik ogranicza limit_szablonow.",
    )
    search_template: str = Field(
        "",
        max_length=80,
        description="Słowa, po których szukasz szablonu w nazwie, opisie, stosie i charakterze "
        "(np. „restaurant”, „portfolio”, „saas landing”, „astro blog”, „dashboard”). Pusto = bez \
filtra.",
    )
    only_ready: bool = Field(
        False,
        description="true = tylko szablony z gotową, zbudowaną witryną (pliki w witryna/, gotowe \
do "
        "wstawienia przez run_program z parametrem strona); pozostałe mają źródła do zbudowania.",
    )
    templates_limit: int = Field(30, ge=1, le=200, description="Ile szablonów zwrócić.")
    search_section: str = Field(
        "",
        max_length=60,
        description=(
            "Fragment nazwy, opisu albo tagu sekcji (np. „cennik”, „opinie”, „hero”, „faq”). "
            "Pusto = początek spisu sekcji."
        ),
    )
    section_limit: int = Field(
        25,
        ge=1,
        le=120,
        description="Ile gotowych sekcji wypisać (spis ma sto kilkadziesiąt pozycji).",
    )


@registry.register(
    "site_kit_catalog",
    """Katalog tego, z czego można zbudować witrynę: ponad tysiąc szablonów otwartych (z licencjami,
stosem i opisem; wyszukiwanie polem szukaj_szablonu), biblioteki bloków oraz zestaw Danaco Web Kit
— presety branżowe, motywy, kroje nagłówkowe, nazwane sekcje z opisami i szablony aplikacji.
Nic nie jest narzucone: przeglądasz kilka kandydatów i wybierasz to, co najlepiej pasuje do
zadania i marki użytkownika.""",
    DirectoryInput,
)
def site_kit_catalog(ctx: ToolContext, args: DirectoryInput) -> ToolResult:
    if not KIT.is_dir():
        raise ToolError("Zestaw Danaco Web Kit nie jest zainstalowany na tym serwerze.")
    collection = _collection()
    data: dict[str, Any] = {
        "presety": _presets(),
        "motywy": _directory_list(KIT / "themes"),
        "kroje_naglowkow": _fonts(),
        # Rodziny sekcji (katalogi) i liczba gotowych sekcji w środku: samo „22 rodzaje”
        # zaniżało obraz zestawu, w którym leży sto kilkadziesiąt gotowych sekcji.
        "rodzaje_sekcji": _directory_list(KIT / "sections"),
        "liczba_sekcji": _section_count(),
        "sekcje": _sections(args.search_section.strip().lower(), args.section_limit),
        "szablony_aplikacji": _directory_list(KIT / "apps"),
        "kolekcja_szablonow": len(collection["szablony"]),
        "biblioteki_blokow": collection["biblioteki_blokow"],
    }
    if args.details or args.search_template.strip() or args.only_ready:
        data["kolekcja"] = _search_template(
            collection["szablony"], args.search_template, args.only_ready, args.templates_limit
        )
    summary = (
        f"Web Kit: {len(data['presety'])} presetów branżowych, {len(data['motywy'])} motywów, "
        f"{data['liczba_sekcji']} sekcji w {len(data['rodzaje_sekcji'])} rodzinach, "
        f"{data['kolekcja_szablonow']} szablonów w kolekcji "
        f"({sum(1 for s in collection['szablony'] if s['gotowa_witryna'])} z gotową witryną)."
    )
    return ToolResult(data, summary)


__all__ = ["site_kit_catalog"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
