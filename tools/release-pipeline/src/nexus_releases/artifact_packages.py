# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/artifact_packages.py
# Responsibility:   Implements artifact_packages.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pakiety rodzaju `package` z `[[packages]]`: koła Pythona (`uv build`) i paczki npm (`pnpm pack`)."""

from __future__ import annotations

import json
import shutil
import tarfile
from pathlib import Path
from typing import Any

from .artifact_files import TOOL_TIMEOUT_S, npm_integrity
from .errors import ReleaseError
from .gate.locks import normalize_python_name
from .gate.run import run_command
from .version import file_checksum

PACKAGES_DIRECTORY = "packages"


def _run(command: list[str], directory: Path) -> None:
    result = run_command(command, directory, limit_s=TOOL_TIMEOUT_S)
    if not result.ok:
        raise ReleaseError(f"{command[0]} (kod {result.code}): {result.output.strip()[-300:]}")


def _single(output: Path, pattern: str) -> Path:
    files = sorted(output.glob(pattern))
    if len(files) != 1:
        raise ReleaseError(f"Budowa pakietu dała {len(files)} plików {pattern}, oczekiwano 1.")
    return files[0]


def _python_entry(directory: Path, output: Path) -> dict[str, Any]:
    _run(["uv", "build", "--wheel", "--out-dir", str(output), str(directory)], directory)
    wheel = _single(output, "*.whl")
    name, version = wheel.name.split("-")[:2]
    return {
        "ecosystem": "python",
        "name": normalize_python_name(name),
        "version": version,
        "file": f"{PACKAGES_DIRECTORY}/{wheel.name}",
        "sha256": file_checksum(wheel),
        "integrity": None,
    }


def _npm_name_version(tarball: Path) -> tuple[str, str]:
    with tarfile.open(tarball, "r:gz") as tar:
        member = tar.extractfile("package/package.json")
        if member is None:
            raise ReleaseError(f"{tarball.name}: brak package/package.json.")
        data = json.loads(member.read())
    return str(data["name"]), str(data["version"])


def _npm_entry(directory: Path, output: Path) -> dict[str, Any]:
    _run(["pnpm", "pack", "--pack-destination", str(output)], directory)
    tarball = _single(output, "*.tgz")
    name, version = _npm_name_version(tarball)
    return {
        "ecosystem": "npm",
        "name": name,
        "version": version,
        "file": f"{PACKAGES_DIRECTORY}/{tarball.name}",
        "sha256": None,
        "integrity": npm_integrity(tarball),
    }


BUILDERS = {"python": _python_entry, "npm": _npm_entry}


def build_packages(
    repository: Path, declared: list[dict[str, Any]], output: Path
) -> list[dict[str, Any]]:
    """Buduje każdy zadeklarowany pakiet w osobnym podkatalogu `output` i zwraca wpisy manifestu."""
    entries = []
    for position, package in enumerate(declared):
        builder = BUILDERS.get(package.get("ecosystem", ""))
        if builder is None or not isinstance(package.get("path"), str):
            raise ReleaseError(
                f"[[packages]] {position + 1}: wymagane `ecosystem` (python, npm) i `path`."
            )
        target = output / str(position)
        target.mkdir(parents=True)
        entry = builder(repository / package["path"], target)
        built = target / Path(entry["file"]).name
        built.replace(output / built.name)
        shutil.rmtree(target)
        entries.append(entry)
    return entries

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
