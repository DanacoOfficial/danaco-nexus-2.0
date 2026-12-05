# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/package_versions.py
# Responsibility:   Implements package_versions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Niezmienność wersji pakietu”: niezmienność numeru wersji pakietu wobec rejestru pakietów."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import tomllib
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from ...environment import (
    NPM_REGISTRY_VARIABLE,
    PYTHON_INDEX_VARIABLE,
    npm_registry,
    python_index,
)
from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command
from .commands import tail

UNPUBLISHED = ("E404", "404 Not Found", "is not in this registry")
VERSION_NUMBER = re.compile(r"\d+")
NPM_RETRIES = (
    "--fetch-retries=1",
    "--fetch-retry-mintimeout=500",
    "--fetch-retry-maxtimeout=2000",
)


class RegistryUnavailable(Exception):
    """Rejestr nie odpowiedział; wersji nie da się porównać."""


def _package_version(package: dict[str, Any], directory: Path) -> str:
    if package["ecosystem"] == "npm":
        return str(json.loads((directory / "package.json").read_text(encoding="utf-8"))["version"])
    project = tomllib.loads((directory / "pyproject.toml").read_text(encoding="utf-8"))
    return str(project["project"]["version"])


def _major(version: str) -> int:
    return int(VERSION_NUMBER.findall(version)[0])


def _version_tuple(version: str) -> tuple[int, ...]:
    return tuple(int(count) for count in VERSION_NUMBER.findall(version))


def _ordering_note(name: str, version: str, published: list[str]) -> str | None:
    higher = [
        w
        for w in published
        if _major(w) == _major(version) and _version_tuple(w) > _version_tuple(version)
    ]
    if higher:
        return f"{name} {version} jest niższa niż opublikowana {max(higher, key=_version_tuple)}"
    return None


def _npm_integrity(file: Path) -> str:
    return "sha512-" + base64.b64encode(hashlib.sha512(file.read_bytes()).digest()).decode()


def _query_npm(arguments: list[str], context: Context) -> tuple[bool, str]:
    url = npm_registry() or ""
    command = ["npm", "view", *arguments, "--registry", url, *NPM_RETRIES]
    result = run_command(command, context.directory, limit_s=120)
    if result.ok:
        return True, result.output.strip()
    if any(marker in result.output for marker in UNPUBLISHED):
        return False, ""
    raise RegistryUnavailable(f"npm view {' '.join(arguments)}: {tail(result.output, 200)}")


def _check_npm(
    context: Context, package: dict[str, Any], directory: Path, version: str
) -> list[str]:
    name = package["name"]
    built = run_command(
        ["npm", "pack", "--silent", "--pack-destination", str(context.work_dir)],
        directory,
        limit_s=600,
    )
    if not built.ok:
        return [f"{name}: npm pack (kod {built.code}): {tail(built.output)}"]
    file = context.work_dir / built.output.strip().splitlines()[-1]
    exists, checksum = _query_npm([f"{name}@{version}", "dist.integrity"], context)
    notes = []
    if exists and checksum != _npm_integrity(file):
        notes.append(
            f"{name} {version}: inna zawartość niż w rejestrze (zmiana bez podniesienia wersji)"
        )
    _, items = _query_npm([name, "versions", "--json"], context)
    published = json.loads(items) if items else []
    published = [published] if isinstance(published, str) else published
    note = _ordering_note(name, version, published)
    return notes + ([note] if note else [])


def _index_page(name: str) -> str:
    url = (python_index() or "").rstrip("/")
    try:
        with urllib.request.urlopen(f"{url}/{name}/", timeout=60) as response:  # noqa: S310
            return response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return ""
        raise RegistryUnavailable(f"indeks {url}: HTTP {error.code}") from error
    except OSError as error:
        raise RegistryUnavailable(f"indeks {url}: {error}") from error


def _check_python(
    context: Context, package: dict[str, Any], directory: Path, version: str
) -> list[str]:
    name = package["name"]
    built = run_command(
        ["uv", "build", "--wheel", "--out-dir", str(context.work_dir / "wheels")],
        directory,
        limit_s=600,
    )
    wheels = sorted((context.work_dir / "wheels").glob("*.whl"))
    if not built.ok or not wheels:
        return [f"{name}: uv build (kod {built.code}): {tail(built.output)}"]
    checksum = hashlib.sha256(wheels[0].read_bytes()).hexdigest()
    page = _index_page(name)
    entries = re.findall(r"href=\"[^\"]*?([^/\"#]+\.whl)#sha256=([0-9a-f]{64})\"", page)
    published = sorted({wheel_name.split("-")[1] for wheel_name, _ in entries})
    notes = []
    if any(wheel_name == wheels[0].name and s != checksum for wheel_name, s in entries):
        notes.append(
            f"{name} {version}: inna zawartość niż w indeksie (zmiana bez podniesienia wersji)"
        )
    note = _ordering_note(name, version, published)
    return notes + ([note] if note else [])


@check(29, "Niezmienność wersji pakietu", profiles={"package"})
def package_immutability(context: Context) -> Outcome:
    packages = context.release.get("packages", [])
    if not packages:
        return Outcome.skipped("brak [[packages]]")
    configured = {"npm": npm_registry(), "python": python_index()}
    packages = [p for p in packages if configured.get(p["ecosystem"]) is not None]
    if not packages:
        return Outcome.skipped(
            f"nie skonfigurowano rejestru ({NPM_REGISTRY_VARIABLE}, {PYTHON_INDEX_VARIABLE})"
        )
    notes: list[str] = []
    warnings: list[str] = []
    for package in packages:
        directory = context.directory / package["path"]
        verify = _check_npm if package["ecosystem"] == "npm" else _check_python
        try:
            notes += verify(context, package, directory, _package_version(package, directory))
        except RegistryUnavailable as error:
            message = f"{package['name']}: rejestr niedostępny ({error})"
            (notes if context.event == "push" else warnings).append(message)
    return Outcome.from_notes(
        "npm view, indeks PEP 503", notes, warnings=warnings, packages=len(packages)
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
