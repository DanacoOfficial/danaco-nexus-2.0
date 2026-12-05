# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/assets.py
# Responsibility:   Implements assets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Biblioteki materiałów serwera: grafika, ruch, media.

Na serwerze leżą gotowe materiały, po które agent ma sięgać zamiast rysować wszystko kodem:
ilustracje SVG, wzory i tekstury teł, gradienty, makiety urządzeń, animowane tła WebGL,
biblioteki animacji CSS, shadery, dźwięki, podkłady muzyczne, LUT-y i przejścia wideo.
Rejestr udostępnia je agentowi.

Są dwa narzędzia:

* ``asset_library`` — co jest w bibliotece (z zawężaniem po nazwie i dziale),
* ``asset_to_site`` — wstawienie wybranego pliku do szkicu strony użytkownika.

Bezpieczeństwo: ścieżka materiału jest rozwiązywana wyłącznie wewnątrz katalogu działu
(symlinki i „..” odpadają), a zapis idzie przez ``SiteStore``, który pilnuje typów plików.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from nexus_agent.creative.site_rules import SiteError
from nexus_agent.creative.sites import site_store
from nexus_agent.programs.paths import program_path
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    registry,
)

#: Działy bibliotek i ich katalogi na serwerze. Ścieżki z otoczenia, żeby instalacja na innym
#: serwerze nie wymagała zmiany kodu.
SECTIONS: dict[str, Path] = {
    "grafika": program_path("grafika", override=os.environ.get("DANACO_NEXUS_2_ASSETS_GRAPHICS")),
    "ruch": program_path("ruch", override=os.environ.get("DANACO_NEXUS_2_ASSETS_MOTION")),
    "media": program_path("media", override=os.environ.get("DANACO_NEXUS_2_ASSETS_MEDIA")),
}
SECTIONS_DESCRIPTIONS = {
    "grafika": "ilustracje SVG, wzory i tekstury teł, gradienty, makiety urządzeń",
    "ruch": "animowane tła WebGL, biblioteki animacji CSS/JS, shadery, animacje Lottie",
    "media": "dźwięki interfejsu, podkłady muzyczne, LUT-y kolorystyczne, przejścia wideo",
}
#: Ile pozycji wraca bez zawężenia — pełne wykazy mają tysiące plików.
LIMIT = 40
#: Pliki służbowe zestawów — nie są materiałem do wstawienia na stronę. Poza wykazami
#: zestawu są tu pliki budowy paczki npm: zestaw przychodzi czasem z całym repozytorium
#: autora, a ``rollup.config.js`` w spisie ilustracji to dla agenta fałszywy trop.
SKIPPED = frozenset(
    {
        "manifest.json",
        "odrzucone.json",
        "package.json",
        "package-lock.json",
        "pnpm-lock.yaml",
        "tsconfig.json",
        "indeks.json",
        "rollup.config.js",
        "vite.config.js",
        "webpack.config.js",
        "gulpfile.js",
        "babel.config.js",
        "jest.config.js",
        "eslint.config.js",
        "postcss.config.js",
        "tailwind.config.js",
        "generator.js",
        "karma.conf.js",
    }
)
#: Katalogi, których zawartość nie jest materiałem: część zestawów niesie ze sobą aplikację
#: przykładową, testy i pliki serwisu kodu. Osobno — katalog z materiałem, którego tutejsze
#: programy nie otworzą (zostaje na dysku, bywa poprawny dla innych narzędzi).
#: „examples” świadomie nie jest pomijane: three.js trzyma tam dodatki (kontrolki, efekty),
#: z których agent naprawdę korzysta.
SKIPPED_DIRECTORIES = frozenset(
    {
        "nieobslugiwane-ffmpeg",
        "_zrodlo",
        "node_modules",
        "zrodlo",
        "example",
        "demo",
        "demos",
        "test",
        "tests",
        "__tests__",
        ".github",
        "coverage",
    }
)
#: Rozszerzenia pokazywane jako materiał (reszta to pliki pomocnicze projektu).
MATERIALS = frozenset(
    {
        ".svg",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".avif",
        ".gif",
        ".json",
        ".css",
        ".js",
        ".mjs",
        ".mp3",
        ".wav",
        ".ogg",
        ".m4a",
        ".flac",
        ".mp4",
        ".webm",
        ".cube",
        ".glsl",
        ".frag",
        ".vert",
        # Funkcja zwraca materiały do renderu 3D (Blender): sceny, mapy oświetlenia, tekstury PBR.
        ".blend",
        ".hdr",
        ".exr",
    }
)


def _directory(section: str) -> Path:
    directory = SECTIONS.get(section)
    if directory is None:
        raise ToolError(f"Nie znam działu {section!r}. Dostępne: {', '.join(sorted(SECTIONS))}.")
    if not directory.is_dir():
        raise ToolError(f"Dział „{section}” nie jest zainstalowany na tym serwerze.")
    return directory


def _manifest(directory: Path) -> list[dict[str, Any]]:
    """Funkcja zwraca wykaz zestawów z ``manifest.json``; przy jego braku zwraca same katalogi
    zestawów."""
    file = directory / "manifest.json"
    if file.is_file():
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = None
        if isinstance(data, list):
            return [p for p in data if isinstance(p, dict)]
        if isinstance(data, dict):
            for key in ("pozycje", "zestawy", "items"):
                if isinstance(data.get(key), list):
                    return [p for p in data[key] if isinstance(p, dict)]
    return [
        {"id": p.name, "nazwa": p.name.replace("-", " "), "katalog": p.name}
        for p in sorted(directory.iterdir())
        if p.is_dir() and not p.name.startswith(".")
    ]


def _shortened_set(position: dict[str, Any]) -> dict[str, Any]:
    """Zestaw w postaci, która mówi agentowi, po co ma po niego sięgnąć."""
    return {
        "id": position.get("id") or position.get("nazwa"),
        "nazwa": position.get("nazwa"),
        "katalog": position.get("katalog"),
        "plikow": position.get("liczba_plikow") or position.get("plikow"),
        "licencja": position.get("licencja"),
        # „zastosowanie” pisze wykonawca instalacji po polsku: kiedy ten zestaw jest właściwy.
        "zastosowanie": str(position.get("zastosowanie") or position.get("opis") or "")[:240],
    }


def _files(directory: Path, needle: str, limit: int) -> list[dict[str, Any]]:
    """Funkcja zwraca materiały pasujące do zapytania — ścieżki względem katalogu działu."""
    result: list[dict[str, Any]] = []
    for file in sorted(directory.rglob("*")):
        if len(result) >= limit:
            break
        if not file.is_file() or file.suffix.lower() not in MATERIALS or file.name in SKIPPED:
            continue
        relative = file.relative_to(directory).as_posix()
        if any(part in SKIPPED_DIRECTORIES for part in file.relative_to(directory).parts[:-1]):
            continue
        if needle and needle not in relative.lower():
            continue
        result.append({"sciezka": relative, "rozmiar_kb": round(file.stat().st_size / 1024, 1)})
    return result


class ListInput(ToolInput):
    section: Literal["", "grafika", "ruch", "media"] = Field(
        default="", description="Dział biblioteki; pusto = przegląd wszystkich działów."
    )
    search: str = Field(
        default="",
        max_length=60,
        description="Fragment ścieżki albo nazwy (np. „peeps”, „gradient”, „whoosh”, „lut”).",
    )
    limit: int = Field(default=25, ge=1, le=LIMIT, description="Ile materiałów wypisać.")


@registry.register(
    "asset_library",
    """Pokazuje, jakie gotowe materiały leżą na serwerze, zanim zaczniesz szukać ich w sieci.
W dziale „grafika” są ilustracje SVG, wzory i tekstury teł, gradienty i makiety urządzeń,
w dziale „ruch” — animowane tła WebGL, biblioteki animacji i shadery, w dziale „media” —
dźwięki, podkłady muzyczne, LUT-y i przejścia wideo. Wszystko jest na miejscu i działa bez
sieci. Wybraną pozycję wstawia do strony asset_to_site.""",
    ListInput,
)
def asset_library(ctx: ToolContext, args: ListInput) -> ToolResult:
    sections = [args.section] if args.section else [d for d in SECTIONS if SECTIONS[d].is_dir()]
    if not sections:
        raise ToolError("Biblioteki materiałów nie są zainstalowane na tym serwerze.")
    needle = args.search.strip().lower()
    data: dict[str, Any] = {"dzialy": {}}
    together = 0
    for name in sections:
        directory = _directory(name)
        files = _files(directory, needle, args.limit)
        all_ = sum(
            1
            for p in directory.rglob("*")
            if p.is_file()
            and p.suffix.lower() in MATERIALS
            and p.name not in SKIPPED
            and not any(part in SKIPPED_DIRECTORIES for part in p.relative_to(directory).parts[:-1])
        )
        together += all_
        sets = [_shortened_set(p) for p in _manifest(directory)]
        if needle:
            matching_sets = [
                z for z in sets if needle in f"{z['id']} {z['nazwa']} {z['zastosowanie']}".lower()
            ]
            sets = matching_sets or sets[:6]
        data["dzialy"][name] = {
            "opis": SECTIONS_DESCRIPTIONS[name],
            "zestawy": sets[:20],
            "zestawow": len(_manifest(directory)),
            "materialow": all_,
            "pasujace": files,
        }
    summary = ", ".join(f"{n}: {data['dzialy'][n]['materialow']}" for n in sections)
    if needle:
        found = sum(len(data["dzialy"][n]["pasujace"]) for n in sections)
        return ToolResult(
            data, f"Materiały pasujące do „{args.search}”: {found} (w bibliotece {together})."
        )
    return ToolResult(data, f"Biblioteki materiałów — {summary} (razem {together} plików).")


class ToSiteInput(ToolInput):
    site: str = Field(
        description="Adres strony użytkownika, do której wstawiamy materiał.", max_length=80
    )
    section: Literal["grafika", "ruch", "media"] = Field(description="Dział biblioteki.")
    path: str = Field(
        description="Ścieżka materiału w dziale, dokładnie jak w asset_library.", max_length=300
    )
    target: str = Field(
        default="",
        max_length=300,
        description=(
            "Ścieżka w szkicu strony (np. „img/tlo.svg”). Pusto = ta sama nazwa w „zasoby/”."
        ),
    )


@registry.register(
    "asset_to_site",
    """Wstawia materiał z biblioteki serwera do szkicu strony użytkownika: ilustrację, wzór tła,
plik animowanego tła, dźwięk. Podajesz dział i ścieżkę z asset_library. Plik trafia do szkicu,
więc odwołujesz się do niego zwykłą ścieżką w HTML i CSS. Publikuje wyłącznie użytkownik.""",
    ToSiteInput,
)
def asset_to_site(ctx: ToolContext, args: ToSiteInput) -> ToolResult:
    directory = _directory(args.section)
    source = (directory / args.path).resolve()
    if not source.is_file() or directory.resolve() not in source.parents:
        raise ToolError(
            f"Dział „{args.section}” nie ma materiału {args.path!r}. Spis daje asset_library."
        )
    if source.suffix.lower() not in MATERIALS or source.name in SKIPPED:
        raise ToolError(f"{source.name} nie jest materiałem do wstawienia na stronę.")
    if any(part in SKIPPED_DIRECTORIES for part in source.relative_to(directory).parts[:-1]):
        raise ToolError(
            f"{source.name} leży w katalogu materiałów, których tutejsze programy nie otworzą."
        )
    target = args.target.strip() or f"zasoby/{source.name}"
    store = site_store(ctx.settings, ctx.owner_id)
    if not store.exists(args.site):
        raise ToolError(f"Nie ma strony „{args.site}”. Najpierw załóż ją w module Strony.")
    try:
        store.write_bytes(args.site, target, source.read_bytes())
    except SiteError as error:
        raise ToolError(f"Nie udało się wstawić {source.name}: {error}") from error
    return ToolResult(
        {"site": args.site, "plik": target, "zrodlo": f"{args.section}/{args.path}"},
        f"Materiał w szkicu strony „{args.site}”: {target}.",
    )


__all__ = ["asset_library", "asset_to_site"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
