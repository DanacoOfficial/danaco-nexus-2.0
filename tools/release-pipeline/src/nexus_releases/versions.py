# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/versions.py
# Responsibility:   Implements versions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Lista wersji składnika z kanałami, w których stoją, i danymi z manifestu."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .errors import IntegrityError
from .storage import Store
from .symlinks import version_name

CHANNELS_DIRECTORY = "channels"
#: Punkty cofnięcia produkcji leżą obok wersji (`releases/<element>/rollback`) i nie są wersją.
ROLLBACKS_DIRECTORY = "rollback"

RELEASE_MANIFEST_NAME = "manifest.json"
_MANIFEST_SIGNATURE = "manifest.json.bundle"


@dataclass(frozen=True)
class VersionInfo:
    version: str
    channels: tuple[str, ...]
    commit: str | None
    pull_request: int | None
    accepted: str | None
    rollback_floor: str | None

    @property
    def rollback_targets(self) -> bool:
        return any("-previous/" in channel for channel in self.channels)


def version_list(version_directory: Path) -> list[str]:
    """Wersje od najstarszej; pomija wpisy ukryte, katalogi `<wersja>.tmp` w trakcie przyjęcia
    katalog kanałów ekosystemu (`ecosystem/channels`) i punkty cofnięcia (`rollback`)."""
    if not version_directory.is_dir():
        return []
    return sorted(
        entry.name
        for entry in version_directory.iterdir()
        if entry.is_dir()
        and not entry.name.startswith(".")
        and not entry.name.endswith(".tmp")
        and entry.name not in (CHANNELS_DIRECTORY, ROLLBACKS_DIRECTORY)
    )


def channel_references(store: Store) -> dict[str, list[str]]:
    """Funkcja zwraca dla każdej wersji wskazanej przez kanał albo listę poprzednich nazwy tych
    wskazań."""
    references: dict[str, list[str]] = {}
    for channel in store.allowed_channels:
        current = version_name(store.channel(channel))
        if current:
            references.setdefault(current, []).append(channel)
        directory = store.previous_directory(channel)
        for numer in range(1, 6):
            previous = version_name(directory / str(numer))
            if previous:
                references.setdefault(previous, []).append(f"{channel}-previous/{numer}")
    return references


def _manifest(version_path: Path) -> dict[str, Any]:
    file = version_path / RELEASE_MANIFEST_NAME
    if not file.is_file():
        return {}
    try:
        return json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise IntegrityError(f"{file}: manifest nie jest poprawnym JSON ({error}).") from error


def _accepted(version_path: Path) -> str | None:
    for name in (_MANIFEST_SIGNATURE, RELEASE_MANIFEST_NAME):
        file = version_path / name
        if file.is_file():
            time = datetime.fromtimestamp(file.stat().st_mtime, tz=UTC)
            return time.strftime("%Y-%m-%dT%H:%M:%SZ")
    return None


def version_infos(store: Store) -> list[VersionInfo]:
    """Wersje od najstarszej z kanałami i danymi manifestu; wersje bez manifestu mają pola puste."""
    references = channel_references(store)
    result = []
    for version in version_list(store.wersje):
        path = store.wersje / version
        manifest = _manifest(path)
        source = manifest.get("source") or {}
        result.append(
            VersionInfo(
                version=version,
                channels=tuple(references.get(version, ())),
                commit=manifest.get("commit"),
                pull_request=source.get("pull_request"),
                accepted=_accepted(path),
                rollback_floor=manifest.get("rollback_floor"),
            )
        )
    return result

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
