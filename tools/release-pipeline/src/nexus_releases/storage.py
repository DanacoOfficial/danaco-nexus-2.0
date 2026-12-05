# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/storage.py
# Responsibility:   Implements storage.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Układ katalogów rejestru: wersje, kanały i blokady składnika albo ekosystemu."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .errors import UsageError, VersionNotFound

COMPONENT_CHANNELS = ("staging", "internal")
ECOSYSTEM_CHANNELS = ("test", "production")
_VERSION = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{7,8}")
_IDENTIFIER = re.compile(r"[a-z][a-z0-9-]*")


def valid_version(name: str) -> bool:
    """Wersja ma postać RRRRMMDD-GGMMSS-skrót commita (7 albo 8 znaków)."""
    return _VERSION.fullmatch(name) is not None


def valid_identifier(name: str) -> bool:
    return _IDENTIFIER.fullmatch(name) is not None


@dataclass(frozen=True)
class Store:
    """Klasa wskazuje miejsce wersji i kanałów jednego składnika albo ekosystemu."""

    wersje: Path
    channels: Path
    locks: Path
    allowed_channels: tuple[str, ...]
    shared_lock: Path | None = None

    def channel(self, name: str) -> Path:
        self.verify_channel(name)
        return self.channels / name

    def previous_directory(self, name: str) -> Path:
        self.verify_channel(name)
        return self.channels / f"{name}-previous"

    def lock_path(self, name: str) -> Path:
        self.verify_channel(name)
        return self.shared_lock or self.locks / f"{name}.lock"

    def verify_channel(self, name: str) -> None:
        if name not in self.allowed_channels:
            allowed = ", ".join(self.allowed_channels)
            raise UsageError(f"Nieznany kanał {name!r}; dozwolone: {allowed}.")

    def verify_version(self, version: str) -> Path:
        """Ścieżka istniejącej wersji; odrzuca nazwy spoza formatu (na przykład z `..`)."""
        if not valid_version(version):
            raise UsageError(f"Niepoprawna nazwa wersji: {version!r}.")
        path = self.wersje / version
        if not path.is_dir():
            raise VersionNotFound(f"Nie ma wersji {version} w {self.wersje}.")
        return path


def component_store(registry: Path, identifier: str, locks: Path) -> Store:
    """Kanały `staging` i `internal` składnika dzielą jedną blokadę (`releases/apps/<id>/`)."""
    if not valid_identifier(identifier):
        raise UsageError(f"Niepoprawny identyfikator składnika: {identifier!r}.")
    root = registry / "apps" / identifier
    return Store(
        wersje=root / "versions",
        channels=root / "channels",
        locks=locks,
        allowed_channels=COMPONENT_CHANNELS,
        shared_lock=locks / "staging" / f"{identifier}.lock",
    )


def ecosystem_store(registry: Path, locks: Path) -> Store:
    """Wersje w `wydania/ecosystem/`, kanały w `wydania/ecosystem/channels/`; każdy kanał ma blokadę
    `<kanał>.lock`."""
    return Store(
        wersje=registry / "ecosystem",
        channels=registry / "ecosystem" / "channels",
        locks=locks,
        allowed_channels=ECOSYSTEM_CHANNELS,
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
