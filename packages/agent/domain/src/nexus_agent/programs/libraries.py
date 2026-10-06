"""Biblioteki materiałów serwera w instrukcji agenta: szablony, bloki, ikony, kroje, style, 3D, ruch.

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

PROGRAMS = Path(os.environ.get("NEXUS_PROGRAMY_SERWERA", "/danaco/programy"))


def _json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _directories(path: Path) -> list[Path]:
    """Podkatalogi bez ukrytych i pomocniczych (``_tools``)."""
    if not path.is_dir():
        return []
    return [p for p in sorted(path.iterdir()) if p.is_dir() and not p.name.startswith((".", "_"))]


def _count(value: int) -> str:
    """Liczba z odstępem tysięcy, jak w polskim tekście (412 503)."""
    return f"{value:,}".replace(",", " ")


def _positions(manifest: dict[str, Any]) -> int:
    positions = manifest.get("pozycje")
    return len(positions) if isinstance(positions, list) else 0


def library_list(root: Path | None = None) -> str:
    """Spis bibliotek do instrukcji agenta; pusty, gdy serwer nie ma żadnej z nich."""
    k = root or PROGRAMS
    web = program_directory("web", k)
    rows: list[str] = []

    collection = web / "kolekcja"
    templates = [p for p in _directories(collection / "szablony") if (p / "meta.json").is_file()]
    if templates:
        ready = sum(1 for p in templates if (p / "witryna").is_dir())
        blocks = len(_directories(collection / "bloki"))
        rows.append(
            f"- **Szablony stron i aplikacji** — projekty otwarte: {_count(len(templates))} (z gotową, "
            f"zbudowaną witryną: {ready}, reszta ze źródłami do zbudowania), biblioteki bloków: {blocks}; "
            f"`{collection / 'szablony'}`, `{collection / 'bloki'}`. Opis każdego "
            "(licencja, stos, charakter, liczba stron) jest w jego `meta.json`; szukasz site_kit_catalog "
            "(pole `szukaj_szablonu`) albo `jq` przez run_program."
        )

    kit = web / "kit"
    if kit.is_dir():
        sections = sum(1 for _ in (kit / "sections").rglob("*.astro")) if (kit / "sections").is_dir() else 0
        rows.append(
            f"- **Danaco Web Kit** — presety branżowe: {len(_directories(kit / 'presets'))}, motywy: "
            f"{len(_directories(kit / 'themes'))}, sekcje: {sections}, szablony aplikacji; `{kit}` "
            "(site_kit_catalog, app_templates)."
        )

    icons = web / "ikony"
    if icons.is_dir():
        sets = icons / "iconify" / "node_modules" / "@iconify" / "json" / "json"
        set_count = sum(1 for _ in sets.glob("*.json")) if sets.is_dir() else 0
        index = icons / "indeks-nazw.tsv"
        try:
            char = sum(1 for _ in index.open(encoding="utf-8")) if index.is_file() else 0
        except OSError:
            char = 0
        inne = [p.name for p in _directories(icons) if p.name != "iconify"]
        rows.append(
            f"- **Ikony** — zestawy Iconify: {set_count} (znaków: {_count(char)}), kolekcje spoza "
            f"Iconify: {len(inne)} (ikony 3D, animowane, emoji, logotypy, znaki płatności, architektura "
            f"chmury); `{icons}` (icon_find)."
        )

    web_fonts = web / "kroje"
    fonts = program_directory("kroje", k)
    if web_fonts.is_dir() or fonts.is_dir():
        google = sum(
            len(_directories(web_fonts / "google" / license_)) for license_ in ("ofl", "apache", "ufl")
        )
        foundries = [p for p in _directories(web_fonts) if p.name != "google"]
        project = _json(fonts / "manifest.json").get("podsumowanie") or {}
        rows.append(
            f"- **Kroje pisma** — do stron: rodziny Google Fonts: {_count(google)}, odlewnie niezależne: "
            f"{len(foundries)} (`{web_fonts}`); do projektów graficznych rodziny: "
            f"{project.get('rodzin', 0)} (`{fonts}`, `manifest.json`; fontconfig widzi je same)."
        )

    libraries_web = program_directory("web-biblioteki", k)
    npm = _json(libraries_web / "manifest.json")
    if npm:
        categories = (npm.get("podsumowanie") or {}).get("wedlug_kategorii") or {}
        largest = ", ".join(
            f"{name} {count}" for name, count in sorted(categories.items(), key=lambda kv: -kv[1])[:8]
        )
        rows.append(
            f"- **Biblioteki npm do stron i aplikacji** — pakiety offline: {_positions(npm)} "
            f"(style i komponenty UI, animacje, 3D, wykresy, mapy, edytory…; najliczniejsze: {largest}): "
            f"`{libraries_web}`, opis w `manifest.json`, pakiety z magazynu pnpm bez sieci "
            "(`danaco-web-katalog`)."
        )

    graphics_directory = program_directory("grafika", k)
    graphics = _json(graphics_directory / "manifest.json")
    if graphics:
        rows.append(
            f"- **Grafika** — kolekcje: {graphics.get('liczba_pozycji') or _positions(graphics)}, pliki: "
            f"{_count(int(graphics.get('suma_plikow') or 0))} — ilustracje, awatary, wzory i tła, "
            f"palety i gradienty, tekstury, makiety urządzeń: `{graphics_directory}` (asset_library)."
        )

    traffic_directory = program_directory("ruch", k)
    traffic = _json(traffic_directory / "manifest.json")
    lottie = _json(web / "lottie" / "indeks.json")
    if traffic or lottie:
        summary = traffic.get("podsumowanie") or {}
        rows.append(
            f"- **Ruch i efekty** — paczki: {summary.get('pozycji', _positions(traffic))}, pliki: "
            f"{_count(int(summary.get('plikow') or 0))} — animowane tła WebGL i canvas, shadery GLSL, "
            f"biblioteki animacji CSS i JS, krzywe i efekty (`{traffic_directory}`); animacje Lottie: "
            f"{_count(int(lottie.get('pozycji') or 0))} (`{web / 'lottie'}`)."
        )

    media_directory = program_directory("media", k)
    media = _json(media_directory / "manifest.json")
    if media:
        rows.append(
            f"- **Dźwięk i wideo** — kolekcje: {media.get('pozycji') or _positions(media)}, pliki: "
            f"{_count(int(media.get('liczba_plikow') or 0))} — dźwięki interfejsu, podkłady "
            f"muzyczne, przejścia wideo, LUT-y, zasoby Blendera: `{media_directory}` (asset_library)."
        )

    directory_3d = program_directory("zasoby-3d", k)
    three_d = _json(directory_3d / "manifest.json")
    if three_d:
        summary = three_d.get("podsumowanie") or {}
        rows.append(
            f"- **3D** — paczki: {summary.get('pozycji', _positions(three_d))} "
            f"({summary.get('rozmiar_gb', '?')} GB) — modele i sceny Kenney, próbki glTF Khronos, "
            f"modele, tekstury i HDRI Poly Haven, materiały PBR ambientCG: `{directory_3d}`."
        )

    if not rows:
        return ""
    rows.append(
        "- **Wszystko naraz** — `danaco-zasoby szukaj <fraza>` przez run_program przeszukuje każdą "
        "z tych bibliotek jednym zapytaniem (np. „kawiarnia”, „loading”, „paper texture”)."
    )
    return "\n".join(rows)
