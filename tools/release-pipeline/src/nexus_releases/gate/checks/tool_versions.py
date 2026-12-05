# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/tool_versions.py
# Responsibility:   Implements tool_versions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Wersje narzędzi”: wersje interpretera i narzędzi wobec `tool-versions.toml`."""

from __future__ import annotations

import json
import platform
import tomllib
from datetime import UTC, date, datetime

from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import tool_version


def _version_number(text: str) -> str:
    """Z wyjścia `narzedzie --version` wyciąga pierwszy token zaczynający się cyfrą."""
    for token in text.replace("v", " ").split():
        if token[:1].isdigit():
            return token
    return ""


def _version_file(context: Context, name: str) -> str | None:
    file = context.directory / name
    return file.read_text(encoding="utf-8").strip() if file.is_file() else None


def _compare(label: str, actual: str | None, expected: str) -> list[str]:
    if actual == expected:
        return []
    return [f"{label}: jest `{actual if actual is not None else 'brak'}`, powinno być `{expected}`"]


def _node_exception(context: Context) -> tuple[str | None, list[str]]:
    """Wyjątek `[node] major` z terminem `until`; bez terminu albo po nim to błąd."""
    declaration = context.release.get("node")
    if not declaration or "major" not in declaration:
        return None, []
    deadline = declaration.get("until")
    if deadline is None:
        return None, ["wyjątek [node] major bez terminu `until`"]
    if date.fromisoformat(str(deadline)) < datetime.now(UTC).date():
        return None, [f"wyjątek [node] major wygasł {deadline}"]
    return str(declaration["major"]), []


def _python(context: Context) -> list[str]:
    pattern = context.tool_versions["python"]
    full = pattern["version"]
    notes = _compare("interpreter Pythona", platform.python_version(), full)
    notes += _compare(
        ".python-version", _version_file(context, ".python-version"), ".".join(full.split(".")[:2])
    )
    uv = _version_number(tool_version("uv", context.directory))
    notes += _compare("uv", uv, context.tool_versions["tools"]["uv"])
    pyproject = context.directory / "pyproject.toml"
    required = None
    if pyproject.is_file():
        project = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("project", {})
        required = project.get("requires-python")
    return notes + _compare("requires-python", required, pattern["requires_python"])


def _node(context: Context) -> list[str]:
    pattern = context.tool_versions["node"]
    major, notes = _node_exception(context)
    full, running = pattern["version"], tool_version("node", context.directory)
    nvmrc, engines = full, pattern["engines"]
    if major is not None:
        nvmrc, engines = major, f">={major} <{int(major) + 1}"
    else:
        notes += _compare("Node", _version_number(running), full)
    notes += _compare(".nvmrc", _version_file(context, ".nvmrc"), nvmrc)
    manifest_file = context.directory / "package.json"
    manifest = {}
    if manifest_file.is_file():
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    notes += _compare("engines.node", manifest.get("engines", {}).get("node"), engines)
    return notes + _pnpm(context, manifest)


def _pnpm(context: Context, manifest: dict[str, object]) -> list[str]:
    """Zainstalowany `pnpm` przy blokadzie i `packageManager` (bez sumy po `+`), gdy wskazuje pnpm."""
    expected = context.tool_versions["tools"]["pnpm"]
    notes = []
    if context.tracked("pnpm-lock.yaml"):
        pnpm = _version_number(tool_version("pnpm", context.directory))
        notes += _compare("pnpm", pnpm, expected)
    declared = manifest.get("packageManager")
    if isinstance(declared, str) and declared.startswith("pnpm@"):
        notes += _compare("packageManager", declared.split("+", 1)[0], f"pnpm@{expected}")
    return notes


@check(1, "Wersje narzędzi", profiles={"python", "node"})
def tool_versions(context: Context) -> Outcome:
    notes: list[str] = []
    if "python" in context.profiles:
        notes += _python(context)
    if "node" in context.profiles:
        notes += _node(context)
    return Outcome.from_notes("tool-versions.toml", notes, violations=len(notes))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
