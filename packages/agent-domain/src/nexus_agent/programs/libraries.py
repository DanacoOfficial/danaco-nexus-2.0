# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/programs/libraries.py
# Responsibility:   Implements libraries.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Biblioteki materiałów serwera w instrukcji agenta: szablony, bloki, ikony, kroje, style, 3D,
ruch.

Biblioteki dostępne dla modelu idą w setki i tysiące (szablony, ikony, kroje, style, efekty 3D,
przejścia), a zarazem nie są modelowi narzucane: model sam wybiera najlepsze. Moduł składa przy
każdym zadaniu spis bibliotek z ich wielkością, miejscem na dysku i sposobem przeszukania.
Niczego nie wybiera za model i nie ustala kolejności
„najpierw to, potem tamto” — liczby biorą się z dysku, więc nowa paczka jest w spisie od razu.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from nexus_agent.programs.paths import program_directory

PROGRAMS = Path(os.environ.get("DANACO_NEXUS_2_SERVER_PROGRAMS", "/danaco-nexus/danaco-programs"))


def _json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _directories(path: Path) -> list[Path]:
    """Funkcja zwraca podkatalogi bez ukrytych i pomocniczych (``_tools``)."""
    if not path.is_dir():
        return []
    return [p for p in sorted(path.iterdir()) if p.is_dir() and not p.name.startswith((".", "_"))]


def _count(value: int) -> str:
    """Funkcja zwraca liczbę z odstępem tysięcy, jak w polskim tekście (412 503)."""
    return f"{value:,}".replace(",", " ")


def _positions(manifest: dict[str, Any]) -> int:
    positions = manifest.get("pozycje")
    return len(positions) if isinstance(positions, list) else 0


def _templates_row(web: Path) -> str | None:
    collection = web / "kolekcja"
    templates = [p for p in _directories(collection / "szablony") if (p / "meta.json").is_file()]
    if not templates:
        return None
    ready = sum(1 for p in templates if (p / "witryna").is_dir())
    blocks = len(_directories(collection / "bloki"))
    return (
        f"- **Szablony stron i aplikacji** — projekty otwarte: {_count(len(templates))} (z gotową, "
        f"zbudowaną witryną: {ready}, reszta ze źródłami do zbudowania), biblioteki bloków: "
        f"{blocks}; "
        f"`{collection / 'szablony'}`, `{collection / 'bloki'}`. Opis każdego "
        "(licencja, stos, charakter, liczba stron) jest w jego `meta.json`; szukasz "
        "site_kit_catalog "
        "(pole `szukaj_szablonu`) albo `jq` przez run_program."
    )


def _kit_row(web: Path) -> str | None:
    kit = web / "kit"
    if not kit.is_dir():
        return None
    sections = (
        sum(1 for _ in (kit / "sections").rglob("*.astro")) if (kit / "sections").is_dir() else 0
    )
    return (
        f"- **Danaco Web Kit** — presety branżowe: {len(_directories(kit / 'presets'))}, motywy: "
        f"{len(_directories(kit / 'themes'))}, sekcje: {sections}, szablony aplikacji; `{kit}` "
        "(site_kit_catalog, app_templates)."
    )


def _icons_row(web: Path) -> str | None:
    icons = web / "ikony"
    if not icons.is_dir():
        return None
    sets = icons / "iconify" / "node_modules" / "@iconify" / "json" / "json"
    set_count = sum(1 for _ in sets.glob("*.json")) if sets.is_dir() else 0
    index = icons / "indeks-nazw.tsv"
    try:
        chars = sum(1 for _ in index.open(encoding="utf-8")) if index.is_file() else 0
    except OSError:
        chars = 0
    others = [p.name for p in _directories(icons) if p.name != "iconify"]
    return (
        f"- **Ikony** — zestawy Iconify: {set_count} (znaków: {_count(chars)}), kolekcje spoza "
        f"Iconify: {len(others)} (ikony 3D, animowane, emoji, logotypy, znaki płatności, "
        f"architektura "
        f"chmury); `{icons}` (icon_find)."
    )


def _fonts_row(web: Path, root: Path) -> str | None:
    web_fonts = web / "kroje"
    fonts = program_directory("kroje", root)
    if not (web_fonts.is_dir() or fonts.is_dir()):
        return None
    google = sum(
        len(_directories(web_fonts / "google" / license_)) for license_ in ("ofl", "apache", "ufl")
    )
    foundries = [p for p in _directories(web_fonts) if p.name != "google"]
    project = _json(fonts / "manifest.json").get("podsumowanie") or {}
    return (
        f"- **Kroje pisma** — do stron: rodziny Google Fonts: {_count(google)}, odlewnie "
        f"niezależne: "
        f"{len(foundries)} (`{web_fonts}`); do projektów graficznych rodziny: "
        f"{project.get('rodzin', 0)} (`{fonts}`, `manifest.json`; fontconfig widzi je same)."
    )


def _npm_row(root: Path) -> str | None:
    libraries_web = program_directory("web-biblioteki", root)
    npm = _json(libraries_web / "manifest.json")
    if not npm:
        return None
    categories = (npm.get("podsumowanie") or {}).get("wedlug_kategorii") or {}
    largest = ", ".join(
        f"{name} {count}" for name, count in sorted(categories.items(), key=lambda kv: -kv[1])[:8]
    )
    return (
        f"- **Biblioteki npm do stron i aplikacji** — pakiety offline: {_positions(npm)} "
        f"(style i komponenty UI, animacje, 3D, wykresy, mapy, edytory…; najliczniejsze: "
        f"{largest}): "
        f"`{libraries_web}`, opis w `manifest.json`, pakiety z magazynu pnpm bez sieci "
        "(`danaco-web-katalog`)."
    )


def _graphics_row(root: Path) -> str | None:
    graphics_directory = program_directory("grafika", root)
    graphics = _json(graphics_directory / "manifest.json")
    if not graphics:
        return None
    return (
        f"- **Grafika** — kolekcje: {graphics.get('liczba_pozycji') or _positions(graphics)}, "
        f"pliki: "
        f"{_count(int(graphics.get('suma_plikow') or 0))} — ilustracje, awatary, wzory i tła, "
        f"palety i gradienty, tekstury, makiety urządzeń: `{graphics_directory}` (asset_library)."
    )


def _traffic_row(web: Path, root: Path) -> str | None:
    traffic_directory = program_directory("ruch", root)
    traffic = _json(traffic_directory / "manifest.json")
    lottie = _json(web / "lottie" / "indeks.json")
    if not (traffic or lottie):
        return None
    summary = traffic.get("podsumowanie") or {}
    return (
        f"- **Ruch i efekty** — paczki: {summary.get('pozycji', _positions(traffic))}, pliki: "
        f"{_count(int(summary.get('plikow') or 0))} — animowane tła WebGL i canvas, shadery GLSL, "
        f"biblioteki animacji CSS i JS, krzywe i efekty (`{traffic_directory}`); animacje Lottie: "
        f"{_count(int(lottie.get('pozycji') or 0))} (`{web / 'lottie'}`)."
    )


def _media_row(root: Path) -> str | None:
    media_directory = program_directory("media", root)
    media = _json(media_directory / "manifest.json")
    if not media:
        return None
    return (
        f"- **Dźwięk i wideo** — kolekcje: {media.get('pozycji') or _positions(media)}, pliki: "
        f"{_count(int(media.get('liczba_plikow') or 0))} — dźwięki interfejsu, podkłady "
        f"muzyczne, przejścia wideo, LUT-y, zasoby Blendera: `{media_directory}` (asset_library)."
    )


def _three_d_row(root: Path) -> str | None:
    directory_3d = program_directory("zasoby-3d", root)
    three_d = _json(directory_3d / "manifest.json")
    if not three_d:
        return None
    summary = three_d.get("podsumowanie") or {}
    return (
        f"- **3D** — paczki: {summary.get('pozycji', _positions(three_d))} "
        f"({summary.get('rozmiar_gb', '?')} GB) — modele i sceny Kenney, próbki glTF Khronos, "
        f"modele, tekstury i HDRI Poly Haven, materiały PBR ambientCG: `{directory_3d}`."
    )


def library_list(root: Path | None = None) -> str:
    """Spis bibliotek do instrukcji agenta; pusty, gdy serwer nie ma żadnej z nich."""
    base = root or PROGRAMS
    web = program_directory("web", base)
    candidates = [
        _templates_row(web),
        _kit_row(web),
        _icons_row(web),
        _fonts_row(web, base),
        _npm_row(base),
        _graphics_row(base),
        _traffic_row(web, base),
        _media_row(base),
        _three_d_row(base),
    ]
    rows = [row for row in candidates if row]
    if not rows:
        return ""
    rows.append(
        "- **Wszystko naraz** — `danaco-zasoby szukaj <fraza>` przez run_program przeszukuje każdą "
        "z tych bibliotek jednym zapytaniem (np. „kawiarnia”, „loading”, „paper texture”)."
    )
    return "\n".join(rows)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
