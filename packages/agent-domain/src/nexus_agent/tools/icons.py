# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/icons.py
# Responsibility:   Implements icons.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Ikony Iconify dla projektów i stron: ponad 400 tysięcy znaków jako gotowy SVG.

Kontrolę kodu, audyt, zrzut i odchudzanie plików strony agent robi sam programami serwera
przez ``run_program``, z plikami strony w katalogu roboczym. Ikony mają własne narzędzie,
bo to katalog zasobów, a nie praca za model.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from typing import Any

from PIL import Image
from pydantic import Field

from nexus_agent.creative.site_rules import SiteError, check_path
from nexus_agent.creative.sites import site_store
from nexus_agent.programs.paths import program_path
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    image_preview,
    registry,
)

ICONS_DIR = program_path("web", "ikony", override=os.environ.get("DANACO_NEXUS_2_ICONS_DIR"))
ICONS_INDEX = ICONS_DIR / "indeks-nazw.tsv"
ICONS_JSON = ICONS_DIR / "iconify" / "node_modules" / "@iconify" / "json" / "json"
PREVIEW = 1280
HUE = re.compile(r"^(#[0-9A-Fa-f]{3,8}|currentColor|[A-Za-z]{3,20})$")
ICON_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}:[a-z0-9][a-z0-9._-]{0,59}$")


# --- ikony ------------------------------------------------------------------------------------

#: Zbiory o spójnym rysunku stawiamy wyżej w wynikach — inaczej wygrywają zbiory przypadkowe.
FIRST_CHOICE_SETS = (
    "lucide",
    "tabler",
    "mdi",
    "ph",
    "material-symbols",
    "heroicons",
    "carbon",
    "bi",
    "solar",
    "fa6-solid",
)


def _icon_matched(query: str, icon_set: str, limit: int) -> list[str]:
    """Nazwy ikon (``zestaw:nazwa``) pasujące do wszystkich słów zapytania."""
    if not ICONS_INDEX.is_file():
        raise ToolError("Zbiór ikon Iconify nie jest dostępny na tym serwerze.")
    words = [word for word in re.split(r"[^a-z0-9]+", query.lower()) if word]
    if not words:
        raise ToolError("Podaj, czego szukasz — np. „envelope”, „shopping cart”, „arrow right”.")
    prefix = icon_set.strip().lower()
    hits: list[tuple[tuple[int, int, int], str]] = []
    with ICONS_INDEX.open(encoding="utf-8", errors="replace") as file:
        for row in file:
            full = row.rstrip("\n")
            if not full:
                continue
            name = full.split("\t", 1)[0]
            collection, _, sama = name.partition(":")
            if prefix and collection != prefix:
                continue
            low = full.lower()
            if not all(word in low for word in words):
                continue
            phrase = "-".join(words)
            accuracy = 0 if sama == phrase else 1 if sama.startswith(phrase) else 2
            preference = (
                FIRST_CHOICE_SETS.index(collection)
                if collection in FIRST_CHOICE_SETS
                else len(FIRST_CHOICE_SETS)
            )
            hits.append(((accuracy, preference, len(sama)), name))
    hits.sort()
    return [name for _, name in hits[: limit * 4]]


def _icons_set(collection: str) -> dict[str, Any]:
    """Plik zbioru Iconify; nazwa jest sprawdzana, więc nie wychodzi poza katalog zbiorów."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", collection):
        raise ToolError(f"Niepoprawna nazwa zbioru ikon: {collection!r}.")
    file = ICONS_JSON / f"{collection}.json"
    if not file.is_file() or not file.resolve().is_relative_to(ICONS_JSON.resolve()):
        raise ToolError(f"Zbiór ikon {collection!r} nie jest dostępny na tym serwerze.")
    return json.loads(file.read_text(encoding="utf-8"))


def _icon_drawing(data: dict[str, Any], name: str) -> tuple[str, int, int] | None:
    """Treść ikony i jej pole rysunku (z rozwinięciem odsyłaczy do ikony źródłowej)."""
    icons = data.get("icons", {})
    aliases = data.get("aliases", {})
    current = name
    for _ in range(5):
        if current in icons:
            icon = icons[current]
            return (
                str(icon.get("body", "")),
                int(icon.get("width") or data.get("width") or 24),
                int(icon.get("height") or data.get("height") or 24),
            )
        alias = aliases.get(current)
        if not alias:
            return None
        current = str(alias.get("parent", ""))
    return None


def _icon_svg(content: str, width: int, height: int, color: str, size: int) -> str:
    """Gotowy dokument SVG jednej ikony."""
    dimension = f' width="{size}" height="{size}"' if size else ""
    style = f' style="color:{color}"' if color != "currentColor" else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}"'
        f"{dimension}{style}>{content}</svg>"
    )


def _icons_preview(ctx: ToolContext, icons: list[dict[str, Any]]) -> list[bytes]:
    """Pasek z wybranymi ikonami — żeby model zobaczył, co proponuje (gdy jest Inkscape)."""
    if not shutil.which("inkscape"):
        return []
    step, side = 96, 64
    parts = []
    for number, icon in enumerate(icons):
        scale = side / max(icon["szerokosc"], icon["wysokosc"])
        parts.append(
            f'<g transform="translate({number * step + 16},16) '
            f'scale({scale:.4f})">{icon["tresc"]}</g>'
        )
    sheet = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{len(icons) * step}" height="96" '
        f'viewBox="0 0 {len(icons) * step} 96"><rect width="100%" height="100%" fill="#ffffff"/>'
        f'<g color="#18181b">{"".join(parts)}</g></svg>'
    )
    source = ctx.output_path("ikony-podglad.svg")
    source.write_text(sheet, encoding="utf-8")
    target = ctx.output_path("ikony-podglad.png")
    try:
        ctx.run_command(
            ["inkscape", str(source), "--export-type=png", f"--export-filename={target}"],
            timeout=120,
        )
    except ToolError:
        return []
    if not target.is_file():
        return []
    with Image.open(target) as image:
        return [image_preview(image, PREVIEW)]


class IconInput(ToolInput):
    query: str = Field(
        min_length=2,
        max_length=60,
        description="Czego szukasz — po angielsku, np. „envelope”, „shopping cart”, „arrow right”.",
    )
    icon_set: str = Field(
        default="",
        max_length=40,
        description=(
            "Ograniczenie do jednego zbioru, np. „lucide”, „mdi”, „tabler”, „material-symbols”."
        ),
    )
    limit: int = Field(default=6, ge=1, le=20, description="Ile propozycji zwrócić.")
    color: str = Field(
        default="currentColor",
        max_length=40,
        description=(
            "Barwa ikony: „currentColor” (dziedziczy kolor tekstu), „#RRGGBB” albo nazwa barwy."
        ),
    )
    size_px: int = Field(
        default=0,
        ge=0,
        le=512,
        description="Rozmiar w pikselach; 0 = bez wymiarów (ikona skaluje się).",
    )
    to_site: str = Field(
        default="",
        max_length=64,
        description=(
            "Adres strony z modułu Strony: zapisz znalezione ikony jako pliki SVG w jej szkicu."
        ),
    )
    directory: str = Field(
        default="img/ikony",
        max_length=200,
        description="Katalog w szkicu strony dla zapisanych ikon.",
    )


def _save_icons(ctx: ToolContext, args: IconInput, found: list[dict[str, Any]]) -> list[str]:
    """Zapisuje znalezione ikony jako pliki SVG w szkicu strony."""
    store = site_store(ctx.settings, ctx.owner_id)
    saved: list[str] = []
    try:
        directory = check_path(args.directory, allow_empty=True)
        for icon in found:
            file_name = f"{icon['nazwa'].replace(':', '-')}.svg"
            path = f"{directory}/{file_name}" if directory else file_name
            write = store.write_bytes(args.to_site, path, icon["svg"].encode("utf-8"))
            saved.append(write["path"])
    except SiteError as error:
        raise ToolError(str(error)) from error
    return saved


@registry.register(
    "icon_find",
    """Znajduje gotową ikonę i wstawia ją do projektu albo do strony.
Zbiór Iconify ma ponad 400 tys. znaków (Lucide, Material, Tabler, Phosphor, logotypy marek);
ikona wraca jako kod SVG, a na życzenie jako plik w szkicu strony. Stosuj, gdy w projekcie
graficznym albo na stronie potrzebny jest symbol: koperta, telefon, koszyk, strzałka, znak
serwisu. Kod SVG możesz wkleić wprost do treści strony albo do własnego rysunku SVG (render
Inkscape'em przez run_program), zamiast rysować symbol ręcznie. Zapytanie podawaj po angielsku.""",
    IconInput,
)
def icon_find(ctx: ToolContext, args: IconInput) -> ToolResult:
    if not HUE.match(args.color):
        raise ToolError(f"Niedozwolona barwa ikony: {args.color!r}")
    names = _icon_matched(args.query, args.icon_set, args.limit)
    if not names:
        raise ToolError(
            f"Nie znalazłem ikony dla {args.query!r} — spróbuj innego słowa po angielsku."
        )
    collections: dict[str, dict[str, Any]] = {}
    found: list[dict[str, Any]] = []
    for full in names:
        ctx.check_cancelled()
        if len(found) >= args.limit:
            break
        if not ICON_NAME.fullmatch(full):
            continue
        collection, _, name = full.partition(":")
        if collection not in collections:
            collections[collection] = _icons_set(collection)
        drawing = _icon_drawing(collections[collection], name)
        if drawing is None:
            continue
        content, width, height = drawing
        found.append(
            {
                "nazwa": full,
                "tresc": content,
                "szerokosc": width,
                "wysokosc": height,
                "svg": _icon_svg(content, width, height, args.color, args.size_px),
            }
        )
    if not found:
        raise ToolError(f"Nie udało się odczytać ikon dla {args.query!r}.")

    saved = _save_icons(ctx, args, found) if args.to_site else []

    data = {
        "ikony": [{"nazwa": poz["nazwa"], "svg": poz["svg"]} for poz in found],
        "zapisane_pliki": saved,
    }
    summary = f"Ikony „{args.query}”: {len(found)}"
    return ToolResult(
        data,
        summary + (f", zapisane w stronie {args.to_site}" if saved else ""),
        images=_icons_preview(ctx, found),
    )


# --- odchudzanie plików strony ----------------------------------------------------------------

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
