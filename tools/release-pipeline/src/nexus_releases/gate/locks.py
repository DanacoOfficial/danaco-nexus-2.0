# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/locks.py
# Responsibility:   Implements locks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odczyt plików blokad (`uv.lock`, `package-lock.json`, `pnpm-lock.yaml`)."""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

PYTHON = "python"
NPM = "npm"

LOCKFILE_NAMES = ("uv.lock", "package-lock.json", "pnpm-lock.yaml", "go.sum", "Cargo.lock")
LOCAL_SOURCES = ("editable", "virtual", "directory", "path", "workspace")
PNPM_HEADER = re.compile(
    r"^  '?/?(?P<name>@[^/@\s']+/[^@/\s']+|[^@/\s']+)[@/](?P<version>[^':\s(]+)[^':]*'?:\s*$"
)
PNPM_INTEGRITY = re.compile(r"integrity:\s*(?P<value>[^\s,}]+)")
PNPM_TARBALL = re.compile(r"tarball:\s*(?P<value>[^\s,}]+)")


@dataclass(frozen=True)
class LockedPackage:
    ecosystem: str
    name: str
    version: str
    source: str = ""
    checksums: tuple[str, ...] = ()

    @property
    def local(self) -> bool:
        return self.source in LOCAL_SOURCES


def normalize_python_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _uv_source(source: dict[str, str]) -> str:
    for kind in LOCAL_SOURCES:
        if kind in source:
            return kind
    return str(source.get("registry", source.get("git", "")))


def _uv_checksums(entry: dict[str, object]) -> tuple[str, ...]:
    files = list(entry.get("wheels", [])) + ([entry["sdist"]] if "sdist" in entry else [])
    return tuple(
        sorted(str(file["hash"]).removeprefix("sha256:") for file in files if "hash" in file)
    )


def read_uv_lock(file: Path) -> list[LockedPackage]:
    entries = tomllib.loads(file.read_text(encoding="utf-8")).get("package", [])
    return [
        LockedPackage(
            PYTHON,
            normalize_python_name(entry["name"]),
            entry.get("version", ""),
            _uv_source(entry.get("source", {})),
            _uv_checksums(entry),
        )
        for entry in entries
    ]


def read_package_lock(file: Path) -> list[LockedPackage]:
    packages = json.loads(file.read_text(encoding="utf-8")).get("packages", {})
    result = []
    for key, entry in packages.items():
        if not key:
            continue
        name = key.rsplit("node_modules/", 1)[-1]
        checksums = (entry["integrity"],) if "integrity" in entry else ()
        result.append(
            LockedPackage(NPM, name, entry.get("version", ""), entry.get("resolved", ""), checksums)
        )
    return result


def read_pnpm_lock(file: Path) -> list[LockedPackage]:
    result: list[LockedPackage] = []
    current: re.Match[str] | None = None
    in_packages = False
    for line in file.read_text(encoding="utf-8").splitlines():
        if re.match(r"^\S", line):
            in_packages = line.startswith("packages:")
            current = None
        elif in_packages and (header := PNPM_HEADER.match(line)):
            current = header
            result.append(LockedPackage(NPM, header["name"], header["version"]))
        elif current and "resolution:" in line:
            integrity = PNPM_INTEGRITY.search(line)
            tarball = PNPM_TARBALL.search(line)
            result[-1] = LockedPackage(
                NPM,
                current["name"],
                current["version"],
                tarball["value"] if tarball else "",
                (integrity["value"],) if integrity else (),
            )
    return result


def read_lockfile(file: Path) -> list[LockedPackage]:
    """Pakiety Pythona i npm z pliku blokady; pozostałe ekosystemy nie mają list zakazanych."""
    if file.name == "uv.lock":
        return read_uv_lock(file)
    if file.name == "package-lock.json":
        return read_package_lock(file)
    if file.name == "pnpm-lock.yaml":
        return read_pnpm_lock(file)
    return []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
