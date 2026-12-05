# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/release_integrity.py
# Responsibility:   Implements release_integrity.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola cykliczna integralności: pliki każdej wersji wskazanej kanałem zgodne z manifestem.

Wersja powstaje w przyjęciu z manifestem sum SHA-256 każdego pliku i nie ma prawa zapisu.
Kontrola przelicza sumy wszystkich wersji, na które wskazuje którykolwiek kanał albo lista
poprzednich (`<kanał>-previous/1-5`), więc zmiana choćby jednego bajtu w wersji, do której da się
jeszcze cofnąć, daje wynik czerwony. Kontrola nic nie zapisuje; timer uruchamia ją co godzinę.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .errors import IntegrityError
from .storage import Store, component_store, ecosystem_store, valid_identifier
from .version import MANIFEST_NAME, verify_manifest
from .versions import RELEASE_MANIFEST_NAME, channel_references

MANIFEST_CHECKSUM_FIELD = "files_manifest_sha256"
LOCKFILE_NAME = "components.lock.json"
ECOSYSTEM_SCOPE = "ecosystem"


@dataclass(frozen=True)
class VersionCheck:
    """Wynik kontroli jednej wersji; `problem` jest pusty, gdy wersja jest zgodna."""

    scope: str
    version: str
    channels: tuple[str, ...]
    problem: str | None = None

    @property
    def ok(self) -> bool:
        return self.problem is None


def _checksum_from_release_manifest(version_path: Path) -> str | None:
    file = version_path / RELEASE_MANIFEST_NAME
    if not file.is_file():
        return None
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise IntegrityError(f"{file}: manifest nie jest poprawnym JSON ({error}).") from error
    checksum = data.get(MANIFEST_CHECKSUM_FIELD)
    return checksum if isinstance(checksum, str) and checksum else None


def _component_version_problem(path: Path) -> str | None:
    files = path / "files"
    manifest = path / MANIFEST_NAME
    if not path.is_dir():
        return "wersji wskazanej przez kanał nie ma w rejestrze"
    if not manifest.is_file():
        return f"brak {MANIFEST_NAME}"
    if not files.is_dir():
        return "brak katalogu files"
    try:
        verify_manifest(files, manifest, _checksum_from_release_manifest(path))
    except (IntegrityError, OSError) as error:
        return str(error)
    return None


def _ecosystem_version_problem(path: Path) -> str | None:
    if not path.is_dir():
        return "wersji wskazanej przez kanał nie ma w rejestrze"
    lockfile = path / LOCKFILE_NAME
    if not lockfile.is_file():
        return f"brak {LOCKFILE_NAME}"
    try:
        data = json.loads(lockfile.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as error:
        return f"{LOCKFILE_NAME} nie do odczytu ({error})"
    if not isinstance(data, dict) or not isinstance(data.get("components"), dict):
        return f"{LOCKFILE_NAME} bez sekcji components"
    return None


def check_store(store: Store, scope: str) -> list[VersionCheck]:
    """Sprawdza każdą wersję wskazaną przez kanał magazynu; wynik w kolejności wersji."""
    verify = (
        _ecosystem_version_problem if scope == ECOSYSTEM_SCOPE else _component_version_problem
    )
    return [
        VersionCheck(scope, version, tuple(channels), verify(store.wersje / version))
        for version, channels in sorted(channel_references(store).items())
    ]


def _component_identifiers(registry: Path) -> list[str]:
    root = registry / "apps"
    if not root.is_dir():
        return []
    return sorted(
        entry.name
        for entry in root.iterdir()
        if entry.is_dir() and valid_identifier(entry.name)
    )


def check_registry(registry: Path, locks: Path) -> list[VersionCheck]:
    """Funkcja kontroluje wszystkie składniki i ekosystem: każdą wersję wskazaną kanałem."""
    results: list[VersionCheck] = []
    for identifier in _component_identifiers(registry):
        store = component_store(registry, identifier, locks)
        results += check_store(store, f"apps/{identifier}")
    results += check_store(ecosystem_store(registry, locks), ECOSYSTEM_SCOPE)
    return results

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
