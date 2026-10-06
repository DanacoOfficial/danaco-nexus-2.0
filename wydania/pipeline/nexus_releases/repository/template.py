"""Szkielet repozytorium: pliki szablonu `packages/repository-template/files` i ich renderowanie."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ..errors import BladUzycia
from ..gate.config import binding_file
from .registry import RepositoryEntry

DEFAULT_TEMPLATE = binding_file(
    Path("packages") / "repository-template" / "files", Path("data") / "repository-template"
)
SUFFIX = ".tmpl"
PLACEHOLDER = re.compile(r"\{%([a-z_]+)%\}")
SHA = re.compile(r"^[0-9a-f]{40}$")
#: pliki, których treść jest w całości zarządzana szablonem (kontrola 2 bramki)
MANAGED_FILES = (
    ".github/workflows/gate.yml",
    ".github/workflows/main-without-pr.yml",
    ".github/actionlint.yaml",
    ".npmrc",
    ".bramka.toml",
    "lefthook.yml",
    "turbo.json",
    "ruff.toml",
    "eslint.rules.mjs",
)
PINNED_SHA = re.compile(r"(nexus-platform/\.github/workflows/gate\.yml@)[0-9a-f]{40}")


def variables(
    entry: RepositoryEntry, tool_versions: dict[str, Any], platform_sha: str
) -> dict[str, str]:
    """Wartości podstawiane do szablonu; wersje pochodzą wyłącznie z `tool-versions.toml`."""
    if not SHA.match(platform_sha):
        raise BladUzycia("Skrót commita nexus-platform musi mieć 40 znaków szesnastkowych.")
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
        "platform_sha": platform_sha,
    }


def render(template: Path, values: dict[str, str]) -> dict[str, str]:
    """Pliki szkieletu jako ścieżka względna (bez `.tmpl`) i treść po podstawieniu wartości."""
    if not template.is_dir():
        raise BladUzycia(f"Brak katalogu szablonu {template}.")
    files: dict[str, str] = {}
    for source in sorted(template.rglob(f"*{SUFFIX}")):
        name = source.relative_to(template).as_posix().removesuffix(SUFFIX)
        files[name] = _substitute(source.read_text(encoding="utf-8"), values, name)
    return files


def _substitute(text: str, values: dict[str, str], file: str) -> str:
    return PLACEHOLDER.sub(lambda match: _value(values, match.group(1), file), text)


def _value(values: dict[str, str], key: str, file: str) -> str:
    if key not in values:
        raise BladUzycia(f"Szablon {file}: nieznana zmienna {{%{key}%}}.")
    return values[key]


def normalize(text: str) -> str:
    """Treść z przypiętym skrótem zastąpionym stałą; skrót różni się między repozytoriami."""
    return PINNED_SHA.sub(r"\1" + "0" * 40, text)
