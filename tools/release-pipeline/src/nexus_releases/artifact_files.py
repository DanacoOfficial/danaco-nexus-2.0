# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/artifact_files.py
# Responsibility:   Implements artifact_files.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zawartość artefaktu: pliki składnika, blokady zależności, lista wymagań dla `.venv`, SBOM."""

from __future__ import annotations

import base64
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from .errors import ReleaseError
from .gate.checks.build import copy_artifact
from .gate.locks import LOCKFILE_NAMES, read_lockfile
from .gate.published import PublishedRow, key, load_published
from .gate.run import run_command

LOCKS_DIRECTORY = "locks"
REQUIREMENTS_FILE = "requirements.lock"
SBOM_FILE = "sbom.cdx.json"
TOOL_TIMEOUT_S = 900


def git_output(directory: Path, *arguments: str) -> str:
    result = run_command(["git", *arguments], directory, limit_s=60)
    if not result.ok:
        raise ReleaseError(f"git {arguments[0]} (kod {result.code}): {result.output.strip()[-300:]}")
    return result.output.strip()


def tracked_files(directory: Path, *patterns: str) -> list[Path]:
    names = git_output(directory, "ls-files", "-z", "--", *patterns).split("\0")
    return [directory / name for name in names if name]


def lock_files(directory: Path) -> list[Path]:
    """Funkcja zwraca pliki blokad śledzone przez git (te same nazwy co w kontroli jakości
    „Podatności zależności”)."""
    found = [
        file
        for name in LOCKFILE_NAMES
        for file in tracked_files(directory, f"*{name}")
        if file.name == name
    ]
    return sorted(found)


def copy_locks(directory: Path, target: Path) -> int:
    """Blokady trafiają do `locks/<ścieżka w repozytorium>`; zwraca ich liczbę."""
    locks = lock_files(directory)
    for file in locks:
        destination = target / LOCKS_DIRECTORY / file.relative_to(directory)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, destination)
    return len(locks)


def write_requirements(directory: Path, target: Path) -> bool:
    """`requirements.lock` z haszami z `uv.lock`; służy do zbudowania `.venv` przy przyjęciu."""
    if not (directory / "uv.lock").is_file():
        return False
    result = run_command(
        [
            "uv",
            "export",
            "--frozen",
            "--no-dev",
            "--no-emit-workspace",
            "--no-header",
            "--format",
            "requirements-txt",
            "--output-file",
            str(target / REQUIREMENTS_FILE),
        ],
        directory,
        limit_s=TOOL_TIMEOUT_S,
    )
    if not result.ok:
        raise ReleaseError(f"uv export (kod {result.code}): {result.output.strip()[-300:]}")
    return True


def collect(directory: Path, release: dict[str, Any], target: Path) -> int:
    """Składa katalog artefaktu i zwraca liczbę dołączonych blokad."""
    copy_artifact(directory, release, tracked_files(directory), target)
    return copy_locks(directory, target)


def generate_sbom(tree: Path, target: Path) -> int:
    """`syft` w formacie CycloneDX; zwraca liczbę komponentów."""
    result = run_command(
        ["syft", f"dir:{tree}", "-q", "-o", f"cyclonedx-json={target}"],
        tree,
        limit_s=TOOL_TIMEOUT_S,
    )
    if not target.is_file():
        raise ReleaseError(f"syft (kod {result.code}): {result.output.strip()[-300:]}")
    return len(json.loads(target.read_text(encoding="utf-8")).get("components", []))


def npm_integrity(file: Path) -> str:
    digest = hashlib.sha512(file.read_bytes()).digest()
    return "sha512-" + base64.b64encode(digest).decode()


def consumed_packages(directory: Path, published_file: Path | None) -> list[dict[str, Any]]:
    """Pakiety wewnętrzne z blokad repozytorium: te, które są w wykazie wydanych."""
    if published_file is None or not published_file.is_file():
        return []
    published = load_published(published_file)
    found: dict[tuple[str, str, str], PublishedRow] = {}
    for file in lock_files(directory):
        for package in read_lockfile(file):
            row = published.get(key(package.ecosystem, package.name, package.version))
            if row is not None:
                found[(row.ecosystem, row.name, row.version)] = row
    return [
        {
            "ecosystem": row.ecosystem,
            "name": row.name,
            "version": row.version,
            "sha256": row.sha256,
            "integrity": row.integrity,
        }
        for _, row in sorted(found.items())
    ]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
