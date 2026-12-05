# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wspólne przygotowanie rejestru próbnego w katalogu tymczasowym."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus_releases.channels import set_channel
from nexus_releases.release_integrity import LOCKFILE_NAME
from nexus_releases.storage import Store, component_store, ecosystem_store
from nexus_releases.version import MANIFEST_NAME, write_manifest

#: Wersje w kolejności budowy (nazwy sortują się jak daty).
WERSJE = [f"2026010{numer}-120000-abc{numer:04d}" for numer in range(1, 9)]


def create_version(store: Store, wersje: list[str]) -> None:
    for version in wersje:
        (store.wersje / version / "files").mkdir(parents=True)


@pytest.fixture(autouse=True)
def package_registries(monkeypatch: pytest.MonkeyPatch) -> None:
    """Adresy rejestrów pakietów wewnętrznych: kontrola `internal_packages` wymaga ich
    konfiguracji."""
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_NPM_REGISTRY", "http://npm-registry.example.test/")
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_PYTHON_INDEX", "http://python-index.example.test/simple/")


@pytest.fixture
def store(tmp_path: Path) -> Store:
    """Fixture zwraca magazyn składnika `identity` z ośmioma wersjami i bez kanałów."""
    store = component_store(tmp_path / "releases", "identity", tmp_path / "locks")
    create_version(store, WERSJE)
    return store


MISSING = "20991231-000000-abcdef0"


def build_version(store: Store, version: str, *, with_checksum: bool = True) -> Path:
    """Funkcja tworzy wersję z plikiem, manifestem sum i (opcjonalnie) sumą manifestu w
    manifest.json."""
    root = store.wersje / version
    files = root / "files"
    files.mkdir(parents=True, exist_ok=True)
    (files / "app.py").write_text(f"print({version!r})\n")
    checksum = write_manifest(files, root / MANIFEST_NAME)
    if with_checksum:
        (root / "manifest.json").write_text(json.dumps({"files_manifest_sha256": checksum}))
    return root


@pytest.fixture
def registry(store: Store) -> Store:
    """Fixture tworzy składnik `identity`: trzy zbudowane wersje, przedsionek i wewnętrzna z
    poprzednią."""
    for version in WERSJE[:3]:
        build_version(store, version)
    for version in WERSJE[:3]:
        set_channel(store, "internal", version, wait_s=0)
    set_channel(store, "staging", WERSJE[2], wait_s=0)
    return store


def build_ecosystem(registry: Path, locks: Path, version: str, lockfile: object) -> Store:
    store = ecosystem_store(registry, locks)
    (store.wersje / version).mkdir(parents=True, exist_ok=True)
    (store.wersje / version / LOCKFILE_NAME).write_text(json.dumps(lockfile))
    set_channel(store, "production", version, wait_s=0)
    return store

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
