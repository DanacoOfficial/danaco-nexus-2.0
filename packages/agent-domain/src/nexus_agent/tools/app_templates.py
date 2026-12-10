# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/app_templates.py
# Responsibility:   Implements app_templates.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Szablony aplikacji serwera: wykaz i założenie projektu z gotowego szablonu.

W ``web/kit/apps`` programów serwera leżą kompletne aplikacje webowe z plikiem opisu
``danaco-szablon.json`` (marka, tokeny, kroje, polecenia dev/build). Narzędzia poniżej
udostępniają je agentowi: na „zrób mi panel” bierze gotowy szablon i przebiera go w markę
użytkownika
zamiast pisać aplikację od zera.

Są dwa narzędzia:

* ``app_templates`` — co jest do wzięcia (z zawężaniem po nazwie i opisie),
* ``app_from_template`` — kopia szablonu jako nowy projekt w module Kod.

Bezpieczeństwo: identyfikator szablonu jest sprawdzany wzorcem i rozwiązywany wyłącznie
wewnątrz katalogu szablonów, a projekt powstaje w przestrzeni konta użytkownika
(``projekty_konta``), nigdy poza nią. Kopiowane są wyłącznie pliki szablonu — bez
``node_modules`` i bez historii gita autora.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

from pydantic import Field

from nexus_agent.engine.code_workspaces import (
    WorkspaceError,
    assign_project,
    existing_project,
    project_dir,
    valid_project_name,
)
from nexus_agent.programs.paths import program_path
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    registry,
)

#: Stała wskazuje katalog szablonów aplikacji. Ze zmiennej otoczenia, żeby instalacja na innym
#: serwerze
#: nie wymagała zmiany kodu.
TEMPLATES = program_path("web", "kit", "apps", override=os.environ.get("DANACO_NEXUS_2_APP_TEMPLATES"))
#: Stała wskazuje kolekcję szablonów otwartych. Część z nich to nie witryny, tylko gotowe aplikacje
#: (panele, dashboardy) — leżały tam od początku, ale narzędzie ich nie widziało, więc
#: agent miał do dyspozycji dwa szablony zamiast kilkudziesięciu.
COLLECTION = program_path("web", "kolekcja", override=os.environ.get("DANACO_NEXUS_2_WEB_COLLECTION"))
#: Po tych określeniach w polu ``charakter`` poznajemy w kolekcji aplikację, a nie witrynę.
APP_CHARACTER = frozenset({"aplikacja", "panel"})
TEMPLATE_DESCRIPTION = "danaco-szablon.json"
#: Czego nie kopiujemy do projektu użytkownika: paczki, wyniki budowy i historia gita autora.
SKIPPED_DIRECTORIES = frozenset(
    {"node_modules", ".git", ".next", "dist", "build", ".turbo", ".cache", ".vercel", "out"}
)
#: Ile plików wolno przenieść. Szablon z tysiącami plików to prawie na pewno szablon
#: z wynikiem budowy w środku — lepiej powiedzieć to wprost niż zapchać dysk konta.
MAX_FILES = 4000
NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}")


def _read_json(file: Path) -> dict[str, Any]:
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _own() -> list[dict[str, Any]]:
    """Funkcja zwraca aplikacje zestawu Danaco — katalog z ``danaco-szablon.json`` w środku."""
    if not TEMPLATES.is_dir():
        return []
    result: list[dict[str, Any]] = []
    for directory in sorted(TEMPLATES.iterdir()):
        if not directory.is_dir() or directory.name.startswith("."):
            continue
        description = _read_json(directory / TEMPLATE_DESCRIPTION)
        if not description:
            continue
        result.append(
            {
                "id": str(description.get("szablon") or directory.name),
                "opis": str(description.get("opis") or "")[:400],
                "marka": description.get("marka") or "",
                "licencja": "własny zestaw Danaco",
                "stos": description.get("stos") or [],
                "dev": description.get("dev") or "",
                "build": description.get("build") or "",
                "pliki_marki": description.get("pliki_marki") or [],
                "tokeny": description.get("tokeny") or "",
                "plikow": _file_count(directory),
                "zrodlo_szablonu": "danaco",
            }
        )
    return result


def _from_collection() -> list[dict[str, Any]]:
    """Funkcja zwraca aplikacje i panele z kolekcji szablonów otwartych (katalog ``zrodlo/``)."""
    root = COLLECTION / "szablony"
    if not root.is_dir():
        return []
    result: list[dict[str, Any]] = []
    for meta in sorted(root.glob("*/meta.json")):
        description = _read_json(meta)
        if not APP_CHARACTER & set(description.get("charakter") or []):
            continue
        source = meta.parent / "zrodlo"
        if not source.is_dir():
            continue
        result.append(
            {
                "id": str(description.get("id") or meta.parent.name),
                "opis": str(description.get("opis") or "")[:400],
                "marka": "",
                "licencja": description.get("licencja") or "",
                "stos": description.get("stos") or [],
                "dev": "",
                "build": "",
                "pliki_marki": [],
                "tokeny": "",
                "plikow": _file_count(source),
                "zrodlo_szablonu": "kolekcja",
                "zrodlo_www": description.get("zrodlo") or "",
            }
        )
    return result


def _templates() -> list[dict[str, Any]]:
    """Funkcja zwraca wszystkie szablony aplikacji: zestaw Danaco i aplikacje z kolekcji
    otwartej."""
    return _own() + _from_collection()


def _file_count(directory: Path) -> int:
    ile = 0
    for path in directory.rglob("*"):
        if path.is_file() and not _skipped(path.relative_to(directory)):
            ile += 1
    return ile


def _skipped(relative: Path) -> bool:
    return any(part in SKIPPED_DIRECTORIES for part in relative.parts)


class AppListInput(ToolInput):
    search: str = Field(
        default="",
        max_length=60,
        description=(
            "Fragment nazwy, opisu albo stosu (np. „panel”, „sklep”, „react”, „vue”, „next”). "
            "Pusto = początek spisu."
        ),
    )
    limit: int = Field(
        default=12, ge=1, le=40, description="Ile pozycji wypisać. Pełny spis ma kilkadziesiąt."
    )


@registry.register(
    "app_templates",
    """Pokazuje 35 gotowych aplikacji webowych leżących na serwerze.
Są wśród nich panele administracyjne, pulpity z danymi, landingi i strony produktowe na React,
Vue, Next, Nuxt, Astro, Bootstrap i Tailwindzie. Sprawdź ten spis, zanim zaczniesz pisać
aplikację od zera: przebranie gotowego szablonu w markę użytkownika jest szybsze i daje lepszy
wynik niż kod pisany od podstaw. Pole `stos` mówi, na czym stoi szablon, `licencja` — na jakich
warunkach wolno go użyć. Wybraną pozycję zakłada app_from_template.""",
    AppListInput,
)
def app_templates(ctx: ToolContext, args: AppListInput) -> ToolResult:
    all_ = _templates()
    if not all_:
        raise ToolError("Szablony aplikacji nie są zainstalowane na tym serwerze.")
    needle = args.search.strip().lower()
    matching = [
        s
        for s in all_
        if not needle
        or needle in f"{s['id']} {s['opis']} {s['marka']} {' '.join(map(str, s['stos']))}".lower()
    ]
    # Pełny spis z opisami to kilkanaście tysięcy znaków w jednej odpowiedzi — tyle kontekstu
    # nie jest potrzebne, żeby wybrać szablon. Liczba wszystkich zostaje w wyniku.
    cutout = (matching or all_)[: args.limit]
    total = len(matching or all_)
    summary = f"Szablony aplikacji: {len(cutout)} z {total}"
    if total > len(cutout):
        summary += " (zaweź spis polem `search` albo podnieś `limit`)"
    return ToolResult(
        {"szablony": cutout, "pasujacych": total, "wszystkich": len(all_)},
        summary + ".",
    )


def _template_directory(name: str) -> tuple[Path, dict[str, Any]]:
    """Funkcja zwraca katalog z plikami szablonu i jego opis — z zestawu Danaco albo z kolekcji
    otwartej.

    Ścieżka jest rozwiązywana wyłącznie wewnątrz katalogu, w którym szablon ma prawo leżeć;
    „..” i dowiązania odpadają razem z resztą.
    """
    own = (TEMPLATES / name).resolve()
    if TEMPLATES.is_dir() and TEMPLATES.resolve() in own.parents and own.is_dir():
        description = _read_json(own / TEMPLATE_DESCRIPTION)
        if not description:
            raise ToolError(
                f"Katalog {name!r} nie jest szablonem aplikacji (brak {TEMPLATE_DESCRIPTION})."
            )
        return own, description

    root = COLLECTION / "szablony"
    position = (root / name).resolve()
    if root.is_dir() and root.resolve() in position.parents and (position / "zrodlo").is_dir():
        description = _read_json(position / "meta.json")
        if not APP_CHARACTER & set(description.get("charakter") or []):
            raise ToolError(
                f"Szablon {name!r} z kolekcji to witryna, nie aplikacja — stronę z niego układasz "
                "przez run_program z parametrem strona."
            )
        return position / "zrodlo", description

    raise ToolError(f"Nie ma szablonu aplikacji {name!r}. Spis daje app_templates.")


class FromAppTemplateInput(ToolInput):
    template: str = Field(
        description="Identyfikator szablonu z app_templates (pole `id`).", max_length=80
    )
    project: str = Field(
        description=(
            "Nazwa nowego projektu w module Kod (litery, cyfry, kropka, podkreślnik, myślnik)."
        ),
        max_length=80,
    )


def _project_target(ctx: ToolContext, project: str) -> Path:
    """Katalog nowego projektu; nazwa musi być poprawna i wolna."""
    if not valid_project_name(project):
        raise ToolError("Niepoprawna nazwa projektu (litery, cyfry, kropka, podkreślnik, myślnik).")
    if existing_project(ctx.settings, project, ctx.owner_id) is not None:
        raise ToolError(f"Projekt „{project}” już istnieje — wybierz inną nazwę.")
    try:
        return project_dir(ctx.settings, project, ctx.owner_id)
    except WorkspaceError as error:
        raise ToolError(str(error)) from error


def _copy_template(ctx: ToolContext, source: Path, target: Path, files: list[Path]) -> int:
    """Kopiuje pliki szablonu do projektu; przy błędzie albo anulowaniu usuwa
    niedokończony projekt."""
    target.mkdir(parents=True, exist_ok=True)
    size = 0
    try:
        for file in files:
            ctx.check_cancelled()
            destination = target / file.relative_to(source)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, destination)
            size += file.stat().st_size
    except BaseException:
        # Projekt w połowie skopiowany jest gorszy niż jego brak: nie ma właściciela,
        # więc w module Kod nie widać go nawet po to, żeby go usunąć.
        shutil.rmtree(target, ignore_errors=True)
        raise
    return size


@registry.register(
    "app_from_template",
    """Zakłada nowy projekt z gotowego szablonu aplikacji i otwiera go w module Kod.
Spis szablonów daje app_templates.""",
    FromAppTemplateInput,
)
def app_from_template(ctx: ToolContext, args: FromAppTemplateInput) -> ToolResult:
    name = args.template.strip()
    if not NAME.fullmatch(name):
        raise ToolError("Nieprawidłowy identyfikator szablonu.")
    source, description = _template_directory(name)
    target = _project_target(ctx, args.project)
    files = [
        p for p in sorted(source.rglob("*")) if p.is_file() and not _skipped(p.relative_to(source))
    ]
    if len(files) > MAX_FILES:
        raise ToolError(
            f"Szablon {name!r} ma {len(files)} plików (limit {MAX_FILES}). "
            "Wygląda na szablon z wynikiem budowy w środku — zgłoś to administratorowi."
        )
    ctx.progress(f"Zakładam projekt „{args.project}” z szablonu {name}…")
    size = _copy_template(ctx, source, target, files)
    assign_project(ctx.settings, args.project, ctx.owner_id)

    data = {
        "projekt": args.project,
        "szablon": name,
        "pliki": len(files),
        "rozmiar_kb": round(size / 1024, 1),
        "marka_szablonu": description.get("marka") or "",
        "pliki_marki": description.get("pliki_marki") or [],
        "tokeny": description.get("tokeny") or "",
        "dev": description.get("dev") or "",
        "build": description.get("build") or "",
        "licencja": description.get("licencja") or "",
        "zrodlo_www": description.get("zrodlo") or "",
        "stos": description.get("stos") or [],
    }
    license_ = f" Licencja szablonu: {data['licencja']}." if data["licencja"] else ""
    if data["pliki_marki"]:
        hint = "Markę podmień w plikach z pola `pliki_marki` i w tokenach z pola `tokeny`."
    else:
        # Szablony z kolekcji otwartej nie mają mapy marki — trzeba ją znaleźć w projekcie.
        data["marka_do_znalezienia"] = True
        hint = (
            "Ten szablon nie ma mapy marki: znajdź w projekcie nazwę i barwy autora "
            "(zacznij od `package.json`, `README`, plików `*.config.*` i arkuszy stylów) "
            "i podmień je na dane użytkownika, zanim mu cokolwiek pokażesz."
        )
    return ToolResult(
        data,
        f"Projekt „{args.project}” założony z szablonu {name}: {len(files)} plików.{license_} "
        f"Otwórz go w module Kod. {hint}",
    )


__all__ = ["app_from_template", "app_templates"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
