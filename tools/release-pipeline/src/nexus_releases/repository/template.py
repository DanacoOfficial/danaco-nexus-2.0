# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/repository/template.py
# Responsibility:   Implements template.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Szkielet repozytorium: pliki szablonu `repository-template/files` i ich renderowanie."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ..environment import TEMPLATE_VARIABLE
from ..errors import UsageError
from ..gate.config import binding_file
from .registry import RepositoryEntry

DEFAULT_TEMPLATE = binding_file(
    TEMPLATE_VARIABLE,
    Path("tools") / "repository-template" / "files",
    Path("data") / "repository-template",
)
SUFFIX = ".tmpl"
PLACEHOLDER = re.compile(r"\{%([a-z_]+)%\}")
#: Stała wymienia pliki, których treść jest w całości zarządzana szablonem (kontrola jakości „Pliki.
#: szablonu”)
MANAGED_FILES = (
    ".npmrc",
    ".quality-check.toml",
    "lefthook.yml",
    "turbo.json",
    "ruff.toml",
    "eslint.rules.mjs",
)
#: Stała wymienia pliki Pythona szkieletu; repozytorium bez profilu `python` ich nie ma.
PYTHON_FILES = ("pyproject.toml", ".python-version", "ruff.toml")


def uses_python(entry: RepositoryEntry) -> bool:
    return "python" in entry.profiles


def managed_files(entry: RepositoryEntry) -> tuple[str, ...]:
    """Funkcja zwraca pliki zarządzane szablonem w repozytorium tego wpisu rejestru."""
    if uses_python(entry):
        return MANAGED_FILES
    return tuple(name for name in MANAGED_FILES if name not in PYTHON_FILES)


def skeleton_files(entry: RepositoryEntry, rendered: dict[str, str]) -> dict[str, str]:
    """Pliki szkieletu dla wpisu rejestru: bez plików Pythona, gdy wpis nie ma profilu `python`."""
    if uses_python(entry):
        return rendered
    return {name: text for name, text in rendered.items() if name not in PYTHON_FILES}


def variables(entry: RepositoryEntry, tool_versions: dict[str, Any]) -> dict[str, str]:
    """Wartości podstawiane do szablonu; wersje pochodzą wyłącznie z `tool-versions.toml`."""
    python, node = tool_versions["python"], tool_versions["node"]
    return {
        "id": entry.id,
        "repository": entry.repository,
        "layer": entry.layer,
        "kinds": json.dumps(entry.kinds),
        "profiles": json.dumps(entry.profiles),
        "python_minor": ".".join(python["version"].split(".")[:2]),
        "requires_python": python["requires_python"],
        "node_version": node["version"],
        "node_engines": node["engines"],
        "pnpm_version": tool_versions["tools"]["pnpm"],
        "turbo_version": tool_versions["tools"]["turbo"],
    }


def render(template: Path, values: dict[str, str]) -> dict[str, str]:
    """Funkcja zwraca pliki szkieletu jako ścieżkę względną (bez `.tmpl`) i treść po podstawieniu
    wartości."""
    if not template.is_dir():
        raise UsageError(f"Brak katalogu szablonu {template}.")
    files: dict[str, str] = {}
    for source in sorted(template.rglob(f"*{SUFFIX}")):
        name = source.relative_to(template).as_posix().removesuffix(SUFFIX)
        files[name] = _substitute(source.read_text(encoding="utf-8"), values, name)
    return files


def _substitute(text: str, values: dict[str, str], file: str) -> str:
    return PLACEHOLDER.sub(lambda match: _value(values, match.group(1), file), text)


def _value(values: dict[str, str], key: str, file: str) -> str:
    if key not in values:
        raise UsageError(f"Szablon {file}: nieznana zmienna {{%{key}%}}.")
    return values[key]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
