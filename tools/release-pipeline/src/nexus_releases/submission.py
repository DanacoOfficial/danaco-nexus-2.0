# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/submission.py
# Responsibility:   Implements submission.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Przesyłka w skrzynce przyjęć: sumy plików i przeniesienie `work/` — `ready/` jednym
`rename(2)`."""

from __future__ import annotations

import os
from pathlib import Path

from .errors import ReleaseError
from .version import file_checksum

SUMS_FILE = "SHA256SUMS"
ARTIFACT_FILE = "artifact.tar.zst"
MANIFEST_FILE = "manifest.json"
SBOM_FILE = "sbom.cdx.json"
REPORT_FILE = "gate-report.json"
PACKAGES_DIRECTORY = "packages"
WORK = "work"
READY = "ready"


def submission_name(repository: str, version: str) -> str:
    return f"{repository}--{version}"


def list_files(directory: Path) -> list[str]:
    """Funkcja zwraca ścieżki względne plików przesyłki (bez `SHA256SUMS`) w kolejności bajtowej."""
    names = [
        file.relative_to(directory).as_posix()
        for file in directory.rglob("*")
        if file.is_file() and file.name != SUMS_FILE
    ]
    return sorted(names, key=lambda name: name.encode())


def write_sums(directory: Path) -> None:
    lines = [f"{file_checksum(directory / name)}  {name}\n" for name in list_files(directory)]
    (directory / SUMS_FILE).write_text("".join(lines), encoding="utf-8")


def read_sums(directory: Path) -> dict[str, str]:
    sums: dict[str, str] = {}
    for number, line in enumerate(
        (directory / SUMS_FILE).read_text(encoding="utf-8").splitlines(), 1
    ):
        digest, separator, name = line.partition("  ")
        if len(digest) != 64 or not separator or not name:
            raise ReleaseError(f"{SUMS_FILE}: niepoprawny wiersz {number}.")
        sums[name] = digest
    return sums


def verify_sums(directory: Path) -> None:
    """Każdy plik przesyłki ma sumę z `SHA256SUMS` i nie ma plików spoza wykazu."""
    expected = read_sums(directory)
    actual = set(list_files(directory))
    problems = [f"brak pliku {name}" for name in sorted(expected.keys() - actual)]
    problems += [f"plik spoza {SUMS_FILE}: {name}" for name in sorted(actual - expected.keys())]
    problems += [
        f"zmieniona suma {name}"
        for name in sorted(expected.keys() & actual)
        if file_checksum(directory / name) != expected[name]
    ]
    if problems:
        raise ReleaseError("Przesyłka niezgodna z SHA256SUMS: " + "; ".join(problems))


def deliver(prepared: Path, incoming: Path) -> Path:
    """Przenosi gotową przesyłkę do `ready/` (jednostka ścieżki widzi tylko kompletne katalogi)."""
    target = incoming / READY / prepared.name
    if target.exists():
        raise ReleaseError(f"Przesyłka {prepared.name} już czeka w {READY}/.")
    os.rename(prepared, target)
    return target

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
