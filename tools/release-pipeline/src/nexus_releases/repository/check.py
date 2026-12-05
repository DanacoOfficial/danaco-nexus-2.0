# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/repository/check.py
# Responsibility:   Implements check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola repozytorium (`repository check`, kontrola jakości „Pliki szablonu”): układ, deklaracja
i dryf szablonu."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from ..errors import UsageError
from ..gate.config import load_release
from ..gate.run import run_command
from .registry import RepositoryEntry
from .scaffold import PACKAGE_FILE, eslint_gaps, package_gaps
from .template import managed_files, render, uses_python, variables
from .template_match import structure_gaps

LAYOUT_DIRECTORIES = frozenset(
    {
        "apps",
        "packages",
        "openapi",
        "contracts",
        "migrations",
        "extensions",
        "config",
        "tests",
        "tools",
        "deploy",
        "docs",
    }
)
SOURCE_REPOSITORY = "platform"


def tracked_files(directory: Path) -> list[str]:
    """Funkcja zwraca pliki śledzone przez git jako ścieżki względne."""
    result = run_command(["git", "ls-files", "-z"], directory, limit_s=60)
    if not result.ok:
        raise UsageError(f"{directory} nie jest repozytorium git: {result.output.strip()}")
    return [name for name in result.output.split("\0") if name]


def check_layout(tracked: list[str]) -> list[str]:
    """Na najwyższym poziomie leżą wyłącznie katalogi z załącznika „Układ repozytorium i struktura
    kodu (model Vercel / Turborepo)”, każdy z `README.md`."""
    top = {name.split("/", 1)[0] for name in tracked if "/" in name}
    findings = [
        f"układ: katalog `{name}/` na najwyższym poziomie jest niedozwolony (zał. A.13)"
        for name in sorted(top - LAYOUT_DIRECTORIES)
    ]
    findings += [
        f"układ: katalog `{name}/` nie ma README.md"
        for name in sorted(top & LAYOUT_DIRECTORIES)
        if f"{name}/README.md" not in tracked
    ]
    return findings


def check_declaration(directory: Path, registry: dict[str, RepositoryEntry]) -> list[str]:
    """Funkcja sprawdza, czy `nexus-release.toml` jest zgodny z wpisem rejestru repozytoriów."""
    try:
        release = load_release(directory)
    except UsageError as error:
        return [f"deklaracja: {error}"]
    entry = registry.get(release["id"])
    if entry is None:
        return [f"deklaracja: id `{release['id']}` nie ma wpisu w rejestrze repozytoriów"]
    findings = []
    if release["layer"] != entry.layer:
        findings.append(f"deklaracja: layer `{release['layer']}`, rejestr ma `{entry.layer}`")
    if release.get("repository", entry.repository) != entry.repository:
        findings.append(
            f"deklaracja: repository `{release['repository']}`, rejestr ma `{entry.repository}`"
        )
    foreign = sorted(set(release["profiles"]) - set(entry.profiles))
    if foreign:
        findings.append(f"deklaracja: profile spoza rejestru: {', '.join(foreign)}")
    if "free" in entry.profiles and "free" not in release["profiles"]:
        findings.append("deklaracja: brak profilu `free` wymaganego przez rejestr")
    return findings


def _uv_index(directory: Path) -> dict[str, Any] | None:
    pyproject = directory / "pyproject.toml"
    if not pyproject.is_file():
        return None
    indexes = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("tool", {}).get("uv", {})
    return next((i for i in indexes.get("index", []) if i.get("name") == "nexus"), None)


def managed_file_gaps(name: str, expected_text: str, actual_text: str) -> list[str]:
    """Uwagi o pliku zarządzanym: plik ze strukturą może dodawać własne ustawienia, tekst musi być
    identyczny."""
    gaps = structure_gaps(name, expected_text, actual_text)
    if gaps is None:
        gaps = [] if actual_text == expected_text else [""]
    if not gaps:
        return []
    detail = ": " + ", ".join(gaps) if gaps != [""] else ""
    reason = "nie zawiera ustawień szablonu" if detail else "różni się od szablonu"
    return [f"szablon: plik {name} {reason}{detail}"]


def check_template(
    directory: Path, entry: RepositoryEntry, tool_versions: dict[str, Any], template: Path
) -> list[str]:
    """Funkcja wykrywa dryf plików zarządzanych szablonem.

    Platforma (`platform`) jest źródłem szablonu, więc sama dryfu nie podlega.
    """
    if entry.id == SOURCE_REPOSITORY:
        return []
    expected = render(template, variables(entry, tool_versions))
    findings = []
    for name in managed_files(entry):
        file = directory / name
        if not file.is_file():
            findings.append(f"szablon: brak pliku {name}")
        else:
            findings += managed_file_gaps(name, expected[name], file.read_text(encoding="utf-8"))
    findings += package_gaps(directory, expected[PACKAGE_FILE]) + eslint_gaps(directory)
    if uses_python(entry):
        wanted = tomllib.loads(expected["pyproject.toml"])["tool"]["uv"]["index"][0]
        if _uv_index(directory) != wanted:
            findings.append("szablon: pyproject.toml nie ma indeksu `nexus` z rejestru pakietów")
    return findings


def check_repository(
    directory: Path,
    registry: dict[str, RepositoryEntry],
    tool_versions: dict[str, Any],
    template: Path,
) -> list[str]:
    """Wszystkie uwagi o repozytorium; pusta lista oznacza zgodność."""
    findings = check_layout(tracked_files(directory))
    declaration = check_declaration(directory, registry)
    findings += declaration
    if not declaration:
        entry = registry[load_release(directory)["id"]]
        findings += check_template(directory, entry, tool_versions, template)
    return findings

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
