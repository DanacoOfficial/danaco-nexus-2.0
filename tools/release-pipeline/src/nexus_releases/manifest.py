# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/manifest.py
# Responsibility:   Implements manifest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Manifest wersji `nexus-release-manifest/1`: opis, wersja składnika i walidacja bez pól dodatkowych."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from .errors import ReleaseError
from .gate.config import LAYERS
from .repository.registry import KINDS

SCHEMA_URL = "https://danaco-nexus.pl/schematy/nexus-release-manifest/1.json"
MANIFEST_FILE = "manifest.json"
SHA256 = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
VERSION = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{8}")
CONTRACT_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
PACKAGE_ECOSYSTEMS = ("python", "npm")
MIGRATION_PHASES = ("expand", "data", "contract")


@dataclass(frozen=True)
class Nullable:
    inner: Any


@dataclass(frozen=True)
class ListOf:
    item: Any


@dataclass(frozen=True)
class MapOf:
    value: Any


@dataclass(frozen=True)
class Pattern:
    regex: re.Pattern[str]


@dataclass(frozen=True)
class OneOf:
    values: tuple[str, ...]


STRING = str
INTEGER = int
FLAG = bool
NUMBER = float
SHA = Pattern(SHA256)
PACKAGE_ENTRY = {
    "ecosystem": OneOf(PACKAGE_ECOSYSTEMS),
    "name": STRING,
    "version": STRING,
    "file": STRING,
    "sha256": Nullable(SHA),
    "integrity": Nullable(STRING),
}
CONSUMED_ENTRY = {
    "ecosystem": OneOf(PACKAGE_ECOSYSTEMS),
    "name": STRING,
    "version": STRING,
    "sha256": Nullable(SHA),
    "integrity": Nullable(STRING),
}

#: Schemat 1. Każdy klucz jest wymagany (brak wartości zapisuje się jako `null`); klucz spoza
#: schematu, na przykład `caddy_fragment` albo `smoke.ready`, odrzuca walidacja.
SCHEMA: dict[str, Any] = {
    "schema": OneOf((SCHEMA_URL,)),
    "component": STRING,
    "repository": STRING,
    "layer": OneOf(LAYERS),
    "version": Pattern(VERSION),
    "client_version": Nullable(STRING),
    "commit": Pattern(COMMIT),
    "kinds": ListOf(OneOf(KINDS)),
    "built_at": STRING,
    "source": {
        "ref": STRING,
        "pull_request": Nullable(INTEGER),
        "preview": FLAG,
    },
    "artifact": {"file": STRING, "sha256": SHA, "size": INTEGER},
    "files_manifest_sha256": SHA,
    "sbom": {"file": STRING, "sha256": SHA, "components": INTEGER},
    "runtime": {"python": Nullable(STRING), "node": Nullable(STRING)},
    "gate": {
        "report_sha256": SHA,
        "tests": {
            "collected": INTEGER,
            "deselected": INTEGER,
            "executed": INTEGER,
            "failed": INTEGER,
            "full_run": FLAG,
        },
        "osv": {"lockfiles": INTEGER, "findings": INTEGER, "ignored": ListOf(STRING)},
        "trivy": {"high": INTEGER, "critical": INTEGER},
        "gitleaks": {"findings": INTEGER},
        "coverage": MapOf(NUMBER),
    },
    "contracts": {"provides": MapOf(Pattern(CONTRACT_VERSION)), "requires": MapOf(STRING)},
    "migrations": ListOf(
        {
            "database": STRING,
            "id": STRING,
            "phase": OneOf(MIGRATION_PHASES),
            "sha256": SHA,
        }
    ),
    "rollback_floor": Nullable(Pattern(VERSION)),
    "smoke": {
        "health": Nullable(STRING),
        "login": FLAG,
        "probes": ListOf(STRING),
        "legacy_health": Nullable(STRING),
    },
    "web": Nullable({"accessibility_paths": ListOf(STRING)}),
    "inputs": MapOf(dict),
    "content_only": Nullable(FLAG),
    "packages": ListOf(PACKAGE_ENTRY),
    "consumes": ListOf(CONSUMED_ENTRY),
    "registry_files": {
        "app_manifest": Nullable(STRING),
        "extension_points": Nullable(STRING),
        "extensions": Nullable(STRING),
    },
}


class ManifestError(ReleaseError):
    """Manifest niezgodny ze schematem 1; `problems` wylicza wszystkie niezgodności."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("Manifest niezgodny ze schematem 1: " + "; ".join(problems))
        self.problems = problems


def _check_mapping(value: Any, spec: dict[str, Any], path: str, problems: list[str]) -> None:
    if not isinstance(value, dict):
        problems.append(f"{path}: oczekiwano obiektu")
        return
    for extra in sorted(value.keys() - spec.keys()):
        problems.append(f"{path}.{extra}: pole spoza schematu 1")
    for key, inner in spec.items():
        if key not in value:
            problems.append(f"{path}.{key}: brak pola")
        else:
            _check(value[key], inner, f"{path}.{key}", problems)


def _check_scalar(value: Any, spec: Any, path: str, problems: list[str]) -> None:
    if isinstance(spec, Pattern):
        if not isinstance(value, str) or not spec.regex.fullmatch(value):
            problems.append(f"{path}: wartość poza wzorcem {spec.regex.pattern}")
    elif isinstance(spec, OneOf):
        if value not in spec.values:
            problems.append(f"{path}: wartość spoza {', '.join(spec.values)}")
    elif spec is INTEGER:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            problems.append(f"{path}: oczekiwano liczby całkowitej nieujemnej")
    elif spec is NUMBER:
        if isinstance(value, bool) or not isinstance(value, int | float):
            problems.append(f"{path}: oczekiwano liczby")
    elif not isinstance(value, spec):
        problems.append(f"{path}: oczekiwano typu {spec.__name__}")


def _check(value: Any, spec: Any, path: str, problems: list[str]) -> None:
    if isinstance(spec, Nullable):
        if value is not None:
            _check(value, spec.inner, path, problems)
    elif isinstance(spec, dict):
        _check_mapping(value, spec, path, problems)
    elif isinstance(spec, ListOf):
        if not isinstance(value, list):
            problems.append(f"{path}: oczekiwano listy")
            return
        for position, item in enumerate(value):
            _check(item, spec.item, f"{path}[{position}]", problems)
    elif isinstance(spec, MapOf):
        if not isinstance(value, dict):
            problems.append(f"{path}: oczekiwano obiektu")
            return
        for key, item in value.items():
            _check(item, spec.value, f"{path}.{key}", problems)
    else:
        _check_scalar(value, spec, path, problems)


def validate_manifest(manifest: Any) -> None:
    """Rzuca `ManifestError` z pełną listą niezgodności; zgodny manifest przechodzi bez wyniku."""
    problems: list[str] = []
    _check(manifest, SCHEMA, "manifest", problems)
    if problems:
        raise ManifestError(problems)


def new_version(commit: str, moment: datetime | None = None) -> str:
    """`<RRRRMMDD>-<GGMMSS>-<commit 8 znaków>` w UTC (platform.md, rozdział „Wersja”)."""
    moment = moment or datetime.now(UTC)
    return f"{moment.astimezone(UTC):%Y%m%d-%H%M%S}-{commit[:8]}"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
