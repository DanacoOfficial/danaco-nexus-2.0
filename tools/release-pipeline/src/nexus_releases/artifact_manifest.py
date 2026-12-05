# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/artifact_manifest.py
# Responsibility:   Implements artifact_manifest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Składanie manifestu wersji z `nexus-release.toml`, raportu kontroli jakości i zbudowanych
plików."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from .errors import ReleaseError
from .manifest import SCHEMA_URL
from .version import file_checksum

#: Stała wymienia kontrole jakości, bez których wersja nie ma dowodu jakości (numery z.
#: `gate/checks`)
REQUIRED_CHECKS = {3: "sekrety", 5: "podatności", 16: "testy", 17: "liczba testów"}
REQUIRED_PUSH_CHECKS = {25: "skan artefaktu", 26: "SBOM"}
REGISTRY_FILES = ("app_manifest", "extension_points", "extensions")
#: Aplikacje mają repozytoria wewnętrzne `<element>/kod` w projekcie danaco-nexus-2.0.
#: (rozstrzygnięcie „Wydanie całej aplikacji”)
REPOSITORY_ROOT = "danaco-nexus-2.0"


def _results(report: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {int(entry["number"]): entry for entry in report.get("checks", [])}


def require_gate(report: dict[str, Any], commit: str) -> dict[int, dict[str, Any]]:
    """Raport musi dotyczyć tego commita i być zielony, z pełnym zestawem kontroli `push`."""
    problems = []
    if report.get("result") != "green":
        problems.append("kontrola jakości nie jest zielona")
    if report.get("event") != "push":
        problems.append("raport nie pochodzi z przebiegu `push`")
    if report.get("preview"):
        problems.append("raport pochodzi z podglądu (--local)")
    if report.get("commit") != commit:
        problems.append("raport dotyczy innego commita niż HEAD")
    results = _results(report)
    for number, name in {**REQUIRED_CHECKS, **REQUIRED_PUSH_CHECKS}.items():
        if results.get(number, {}).get("result") != "green":
            problems.append(f"brak zielonej kontroli {number} ({name})")
    if problems:
        raise ReleaseError(
            "Raport kontroli jakości nie uprawnia do artefaktu: " + "; ".join(problems)
        )
    return results


def gate_section(results: dict[int, dict[str, Any]], report_sha256: str) -> dict[str, Any]:
    tests = results[17]["counts"]
    coverage = {
        name.removeprefix("coverage_"): value
        for name, value in results.get(18, {}).get("counts", {}).items()
        if name.startswith("coverage_")
    }
    return {
        "report_sha256": report_sha256,
        "tests": {
            "collected": tests["collected"],
            "deselected": tests["deselected"],
            "executed": tests["executed"],
            "failed": 0,
            "full_run": bool(results[16]["counts"].get("full_run")),
        },
        "osv": {
            "lockfiles": results[5]["counts"].get("locks", 0),
            "findings": results[5]["counts"].get("vulnerabilities", 0),
            "ignored": [],
        },
        "trivy": {"high": 0, "critical": 0},
        "gitleaks": {"findings": results[3]["counts"].get("findings", 0)},
        "coverage": coverage,
    }


def _migrations(directory: Path, declared: list[dict[str, Any]]) -> list[dict[str, Any]]:
    entries = []
    for migration in declared:
        file = directory / str(migration.get("file", ""))
        if not file.is_file():
            raise ReleaseError(f"[[migrations]] {migration.get('id')}: brak pliku {file.name}.")
        entries.append(
            {
                "database": migration["database"],
                "id": migration["id"],
                "phase": migration["phase"],
                "sha256": file_checksum(file),
            }
        )
    return entries


def _runtime(directory: Path) -> dict[str, str | None]:
    def read(name: str) -> str | None:
        file = directory / name
        return file.read_text(encoding="utf-8").strip() if file.is_file() else None

    return {"python": read(".python-version"), "node": read(".nvmrc")}


def _smoke(release: dict[str, Any]) -> dict[str, Any]:
    declared = release.get("smoke", {})
    return {
        "health": declared.get("health"),
        "login": bool(declared.get("login", False)),
        "probes": list(declared.get("probes", [])),
        "legacy_health": declared.get("legacy_health"),
    }


def build_manifest(
    *,
    release: dict[str, Any],
    repository: str,
    directory: Path,
    runtime_directory: Path,
    version: str,
    commit: str,
    built_at: datetime,
    artifact: dict[str, Any],
    files_manifest_sha256: str,
    sbom: dict[str, Any],
    gate: dict[str, Any],
    packages: list[dict[str, Any]],
    consumes: list[dict[str, Any]],
) -> dict[str, Any]:
    kinds = list(release.get("kinds", []))
    contracts = release.get("contracts", {})
    registry_files = release.get("registry_files", {})
    return {
        "schema": SCHEMA_URL,
        "component": release["id"],
        "repository": f"{REPOSITORY_ROOT}/{repository}",
        "layer": release["layer"],
        "version": version,
        "client_version": release.get("client_version"),
        "commit": commit,
        "kinds": kinds,
        "built_at": built_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": {"ref": "refs/heads/main", "pull_request": None, "preview": False},
        "artifact": artifact,
        "files_manifest_sha256": files_manifest_sha256,
        "sbom": sbom,
        "runtime": _runtime(runtime_directory),
        "gate": gate,
        "contracts": {
            "provides": dict(contracts.get("provides", {})),
            "requires": dict(contracts.get("requires", {})),
        },
        "migrations": _migrations(directory, release.get("migrations", [])),
        "rollback_floor": release.get("rollback_floor"),
        "smoke": _smoke(release),
        "web": (
            {"accessibility_paths": list(release.get("accessibility", {}).get("paths", []))}
            if "web" in kinds
            else None
        ),
        "inputs": dict(release.get("inputs", {})),
        "content_only": release.get("content_only"),
        "packages": packages,
        "consumes": consumes,
        "registry_files": {name: registry_files.get(name) for name in REGISTRY_FILES},
    }

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
