# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/repository/scaffold.py
# Responsibility:   Implements scaffold.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pliki szkieletu spoza pełnego zarządzania: luki w `package.json` i `eslint.config.mjs` oraz ich
naprawa."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..errors import UsageError
from ..gate.config import load_release
from .registry import RepositoryEntry
from .template import managed_files, render, variables
from .template_match import structure_gaps

PACKAGE_FILE = "package.json"
ESLINT_FILE = "eslint.config.mjs"
ESLINT_RULES_FILE = "eslint.rules.mjs"
#: Stała wymienia pliki, które ESLint czyta przed `eslint.config.mjs`, przez co reguły szablonu.
#: przestają działać
ESLINT_SHADOWING_FILES = ("eslint.config.js", "eslint.config.cjs", "eslint.config.ts")
ESLINT_IMPORT = f'import {{ sizeRules }} from "./{ESLINT_RULES_FILE}";\n'
ESLINT_EXPORT_START = "export default ["
PACKAGE_SECTIONS = ("scripts", "devDependencies")


def _read_package(directory: Path) -> dict[str, Any] | None:
    file = directory / PACKAGE_FILE
    return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else None


def package_gaps(directory: Path, expected_text: str) -> list[str]:
    """Zadania Turborepo, `packageManager` i `turbo`, których `package.json` składnika jeszcze nie
    ma."""
    actual = _read_package(directory)
    if actual is None:
        return [f"szablon: brak pliku {PACKAGE_FILE}"]
    expected = json.loads(expected_text)
    gaps = (
        [f"szablon: {PACKAGE_FILE} bez pola packageManager"]
        if "packageManager" not in actual
        else []
    )
    for section in PACKAGE_SECTIONS:
        present = actual.get(section, {})
        gaps += [
            f"szablon: {PACKAGE_FILE} bez {section}.{key}"
            for key in expected[section]
            if key not in present
        ]
    return gaps


def eslint_gaps(directory: Path) -> list[str]:
    """Konfiguracja ESLint musi włączać reguły rozmiaru z `eslint.rules.mjs`."""
    shadowing = [name for name in ESLINT_SHADOWING_FILES if (directory / name).is_file()]
    if shadowing:
        return [f"szablon: {name} przesłania {ESLINT_FILE}" for name in shadowing]
    file = directory / ESLINT_FILE
    if not file.is_file():
        return [f"szablon: brak pliku {ESLINT_FILE}"]
    if ESLINT_RULES_FILE not in file.read_text(encoding="utf-8"):
        return [f"szablon: {ESLINT_FILE} nie włącza reguł rozmiaru z {ESLINT_RULES_FILE}"]
    return []


def _write(directory: Path, name: str, text: str) -> None:
    target = directory / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _drifted(name: str, expected_text: str, actual_text: str) -> bool:
    gaps = structure_gaps(name, expected_text, actual_text)
    return bool(gaps) if gaps is not None else actual_text != expected_text


def _repair_managed(directory: Path, expected: dict[str, str], names: tuple[str, ...]) -> list[str]:
    changed = []
    for name in names:
        file = directory / name
        if not file.is_file() or _drifted(name, expected[name], file.read_text(encoding="utf-8")):
            _write(directory, name, expected[name])
            changed.append(name)
    return changed


def _repair_package(directory: Path, expected_text: str) -> list[str]:
    actual = _read_package(directory)
    if actual is None:
        _write(directory, PACKAGE_FILE, expected_text)
        return [PACKAGE_FILE]
    if not package_gaps(directory, expected_text):
        return []
    expected = json.loads(expected_text)
    actual.setdefault("packageManager", expected["packageManager"])
    for section in PACKAGE_SECTIONS:
        merged = {**expected[section], **actual.get(section, {})}
        actual[section] = merged
    _write(directory, PACKAGE_FILE, json.dumps(actual, indent=2, ensure_ascii=False) + "\n")
    return [PACKAGE_FILE]


def _repair_eslint(directory: Path, expected_text: str) -> list[str]:
    if not eslint_gaps(directory):
        return []
    shadowing = [name for name in ESLINT_SHADOWING_FILES if (directory / name).is_file()]
    if shadowing:
        raise UsageError(
            f"{', '.join(shadowing)} przesłania {ESLINT_FILE}; przenieś ustawienia do {ESLINT_FILE}."
        )
    file = directory / ESLINT_FILE
    if not file.is_file():
        _write(directory, ESLINT_FILE, expected_text)
        return [ESLINT_FILE]
    text = file.read_text(encoding="utf-8")
    if ESLINT_EXPORT_START not in text:
        raise UsageError(
            f"{ESLINT_FILE}: brak `{ESLINT_EXPORT_START}`; dopisz ręcznie import i `...sizeRules`."
        )
    spread = ESLINT_EXPORT_START + "...sizeRules, "
    _write(directory, ESLINT_FILE, ESLINT_IMPORT + text.replace(ESLINT_EXPORT_START, spread, 1))
    return [ESLINT_FILE]


def repair_repository(
    directory: Path,
    registry: dict[str, RepositoryEntry],
    tool_versions: dict[str, Any],
    template: Path,
) -> list[str]:
    """Dogrywa pliki szkieletu do repozytorium założonego wcześniej; zwraca zmienione pliki."""
    release = load_release(directory)
    if release["id"] not in registry:
        raise UsageError(f"Id `{release['id']}` nie ma wpisu w rejestrze repozytoriów.")
    entry = registry[release["id"]]
    expected = render(template, variables(entry, tool_versions))
    return (
        _repair_managed(directory, expected, managed_files(entry))
        + _repair_package(directory, expected[PACKAGE_FILE])
        + _repair_eslint(directory, expected[ESLINT_FILE])
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
