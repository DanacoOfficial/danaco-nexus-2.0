# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/internal_packages.py
# Responsibility:   Implements internal_packages.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Źródło pakietów wewnętrznych”: pakiety wewnętrzne `@nexus/*` i `nexus-*` tylko z rejestru pakietów."""

from __future__ import annotations

import tomllib
from pathlib import Path

from ...environment import (
    NPM_REGISTRY_VARIABLE,
    PYTHON_INDEX_VARIABLE,
    npm_registry,
    python_index,
)
from ..context import Context
from ..locks import NPM, PYTHON, LockedPackage, read_lockfile
from ..published import Key, PublishedRow, key, load_published
from ..registry import check
from ..result import Outcome
from .dependencies import named_files

PUBLIC_NPM = "registry.npmjs.org/@nexus"
PYTHON_PREFIX = "nexus-"
NPM_LOCKFILES = ("pnpm-lock.yaml", "package-lock.json")


def _internal(package: LockedPackage) -> bool:
    if package.local:
        return False
    if package.ecosystem == NPM:
        return npm_registry() is not None and package.name.startswith("@nexus/")
    return python_index() is not None and package.name.startswith(PYTHON_PREFIX)


def _npmrc_line() -> str:
    return f"@nexus:registry={npm_registry()}"


def _source_valid(file: Path, package: LockedPackage) -> bool:
    if package.ecosystem == PYTHON:
        return package.source == python_index()
    if file.name == "pnpm-lock.yaml" and not package.source:
        return True
    return package.source.startswith(npm_registry() or "")


def _checksum_matches(package: LockedPackage, row: PublishedRow) -> bool:
    if package.ecosystem == PYTHON:
        return row.sha256 is not None and row.sha256 in package.checksums
    return row.integrity is not None and row.integrity in package.checksums


def _package_notes(
    context: Context,
    file: Path,
    package: LockedPackage,
    published: dict[Key, PublishedRow] | None,
) -> tuple[list[str], list[str]]:
    notes: list[str] = []
    warnings: list[str] = []
    label = f"{context.relative(file)}: {package.name} {package.version}"
    if not _source_valid(file, package):
        notes.append(f"{label} ze źródła `{package.source}` zamiast z rejestru pakietów")
    if published is None:
        return notes, warnings
    row = published.get(key(package.ecosystem, package.name, package.version))
    if row is None or row.withdrawn:
        message = f"{label} nie ma w wykazie wydanych (kandydat bez promocji)"
        (notes if context.event == "push" else warnings).append(message)
    elif not _checksum_matches(package, row):
        notes.append(f"{label} ma sumę inną niż w wykazie wydanych")
    return notes, warnings


def _published_register(context: Context) -> dict[Key, PublishedRow] | None:
    if context.published_jsonl is None or not context.published_jsonl.is_file():
        return None
    return load_published(context.published_jsonl)


def _npm_notes(context: Context) -> list[str]:
    notes: list[str] = []
    npmrc = context.directory / ".npmrc"
    lines = npmrc.read_text(encoding="utf-8").splitlines() if npmrc.is_file() else []
    if _npmrc_line() not in (row.strip() for row in lines):
        notes.append(f".npmrc: brak wiersza `{_npmrc_line()}`")
    for name in NPM_LOCKFILES:
        for file in named_files(context, name):
            if PUBLIC_NPM in file.read_text(encoding="utf-8"):
                notes.append(f"{context.relative(file)}: pakiet @nexus/* z registry.npmjs.org")
    return notes


def _uv_notes(context: Context) -> list[str]:
    file = context.directory / "pyproject.toml"
    if not file.is_file():
        return ["pyproject.toml: brak pliku"]
    uv = tomllib.loads(file.read_text(encoding="utf-8")).get("tool", {}).get("uv", {})
    index = next((entry for entry in uv.get("index", []) if entry.get("name") == "nexus"), None)
    if index is None:
        return ['pyproject.toml: brak `[[tool.uv.index]] name = "nexus"`']
    notes = []
    if index.get("url") != python_index():
        notes.append(f"pyproject.toml: indeks `nexus` ma adres inny niż {python_index()}")
    if index.get("explicit") is not True:
        notes.append("pyproject.toml: indeks `nexus` bez `explicit = true`")
    sources = uv.get("sources", {})
    for package in _locked_internal_packages(context, "uv.lock"):
        if sources.get(package.name, {}).get("index") != "nexus":
            notes.append(
                f'pyproject.toml: `{package.name}` bez `[tool.uv.sources] index = "nexus"`'
            )
    return notes


def _locked_internal_packages(context: Context, lockfile_name: str) -> list[LockedPackage]:
    return [
        package
        for file in named_files(context, lockfile_name)
        for package in read_lockfile(file)
        if _internal(package)
    ]


PROFILE_LOCKFILES = (
    ("python", "uv.lock"),
    ("node", "pnpm-lock.yaml"),
    ("node", "package-lock.json"),
)


def _lockfile_notes(context: Context) -> tuple[list[str], list[str], int]:
    published = _published_register(context)
    notes: list[str] = []
    warnings: list[str] = []
    checked = 0
    for profile, name in PROFILE_LOCKFILES:
        if profile not in context.profiles:
            continue
        for file in named_files(context, name):
            for package in filter(_internal, read_lockfile(file)):
                checked += 1
                error, warning = _package_notes(context, file, package, published)
                notes += error
                warnings += warning
    if published is None and checked and context.event == "push":
        notes.append("brak wykazu wydanych (--wydane): nie można sprawdzić promocji pakietów")
    return notes, warnings, checked


@check(28, "Źródło pakietów wewnętrznych", profiles={"python", "node"})
def internal_packages(context: Context) -> Outcome:
    if npm_registry() is None and python_index() is None:
        return Outcome.skipped(
            f"nie skonfigurowano rejestru ({NPM_REGISTRY_VARIABLE}, {PYTHON_INDEX_VARIABLE})"
        )
    notes: list[str] = []
    if "node" in context.profiles and npm_registry() is not None:
        notes += _npm_notes(context)
    if "python" in context.profiles and python_index() is not None:
        notes += _uv_notes(context)
    locks, warnings, checked = _lockfile_notes(context)
    return Outcome.from_notes(
        "rejestr pakietów", notes + locks, "", warnings=warnings, packages=checked
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
