# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_release_integrity.py
# Responsibility:   Implements test_release_integrity.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola cykliczna: wersje wskazane kanałami zgodne z manifestem, bajt po bajcie."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import MISSING, build_ecosystem, build_version
from conftest import WERSJE as VERSIONS
from nexus_releases.channels import set_channel
from nexus_releases.release_integrity import (
    ECOSYSTEM_SCOPE,
    LOCKFILE_NAME,
    check_registry,
    check_store,
)
from nexus_releases.storage import Store, component_store
from nexus_releases.version import MANIFEST_NAME, harden, write_manifest


def problems(store: Store) -> dict[str, str | None]:
    return {result.version: result.problem for result in check_store(store, "apps/identity")}


def test_matching_versions_from_channels_give_green_result(registry: Store) -> None:
    results = check_store(registry, "apps/identity")
    assert [result.version for result in results] == VERSIONS[:3]
    assert all(result.ok for result in results)
    assert results[2].channels == ("staging", "internal")
    assert results[0].channels == ("internal-previous/2",)


def test_versions_without_channel_are_not_verified(registry: Store) -> None:
    assert VERSIONS[5] not in problems(registry)


@pytest.mark.parametrize("version", [VERSIONS[2], VERSIONS[0]], ids=["biezaca", "poprzednia"])
def test_byte_change_in_channel_version_gives_error(registry: Store, version: str) -> None:
    file = registry.wersje / version / "files" / "app.py"
    file.chmod(0o644)
    data = bytearray(file.read_bytes())
    data[0] ^= 1
    file.write_bytes(bytes(data))
    results = problems(registry)
    assert "zmienione ['app.py']" in (results[version] or "")
    assert [w for w, problem in results.items() if problem] == [version]


def test_excess_and_missing_file_is_error(registry: Store) -> None:
    (registry.wersje / VERSIONS[2] / "files" / "nowy.py").write_text("x")
    (registry.wersje / VERSIONS[1] / "files" / "app.py").unlink()
    results = problems(registry)
    assert "nadmiarowe ['nowy.py']" in (results[VERSIONS[2]] or "")
    assert "brakuje ['app.py']" in (results[VERSIONS[1]] or "")


def test_manifest_replacement_detected_by_release_manifest_checksum(registry: Store) -> None:
    root = registry.wersje / VERSIONS[2]
    file = root / "files" / "app.py"
    file.write_text("zlosliwy kod\n")
    write_manifest(root / "files", root / MANIFEST_NAME)
    assert "Suma" in (problems(registry)[VERSIONS[2]] or "")


def test_version_without_checksum_in_release_manifest_is_checked_by_manifest_alone(
    store: Store,
) -> None:
    build_version(store, VERSIONS[0], with_checksum=False)
    set_channel(store, "internal", VERSIONS[0], wait_s=0)
    assert problems(store) == {VERSIONS[0]: None}


def test_missing_manifest_files_directory_and_version(registry: Store) -> None:
    (registry.wersje / VERSIONS[2] / MANIFEST_NAME).unlink()
    (registry.wersje / VERSIONS[1] / MANIFEST_NAME).rename(registry.wersje / VERSIONS[1] / "inny")
    for file in (registry.wersje / VERSIONS[0] / "files").iterdir():
        file.unlink()
    (registry.wersje / VERSIONS[0] / "files").rmdir()
    results = problems(registry)
    assert results[VERSIONS[2]] == f"brak {MANIFEST_NAME}"
    assert results[VERSIONS[1]] == f"brak {MANIFEST_NAME}"
    assert results[VERSIONS[0]] == "brak katalogu files"


def test_channel_pointing_to_nonexistent_version(registry: Store) -> None:
    registry.channel("staging").unlink()
    registry.channel("staging").symlink_to(registry.wersje / MISSING)
    assert problems(registry)[MISSING] == "wersji wskazanej przez kanał nie ma w rejestrze"


def test_corrupted_release_manifest_is_version_error(registry: Store) -> None:
    (registry.wersje / VERSIONS[2] / "manifest.json").write_text("{zepsuty")
    assert "nie jest poprawnym JSON" in (problems(registry)[VERSIONS[2]] or "")


def test_hardened_version_without_write_permission_is_read(registry: Store) -> None:
    for version in VERSIONS[:3]:
        harden(registry.wersje / version)
    assert all(result.ok for result in check_store(registry, "apps/identity"))


def test_ecosystem_requires_valid_lockfile(tmp_path: Path) -> None:
    registry, locks = tmp_path / "releases", tmp_path / "locks"
    store = build_ecosystem(registry, locks, VERSIONS[0], {"components": {}})
    assert [w.problem for w in check_store(store, ECOSYSTEM_SCOPE)] == [None]

    (store.wersje / VERSIONS[0] / LOCKFILE_NAME).write_text("{zepsuty")
    assert "nie do odczytu" in (check_store(store, ECOSYSTEM_SCOPE)[0].problem or "")
    (store.wersje / VERSIONS[0] / LOCKFILE_NAME).write_text("[]")
    assert "bez sekcji components" in (check_store(store, ECOSYSTEM_SCOPE)[0].problem or "")
    (store.wersje / VERSIONS[0] / LOCKFILE_NAME).unlink()
    assert check_store(store, ECOSYSTEM_SCOPE)[0].problem == f"brak {LOCKFILE_NAME}"


def test_ecosystem_pointing_to_missing_version(tmp_path: Path) -> None:
    store = build_ecosystem(tmp_path / "r", tmp_path / "b", VERSIONS[0], {"components": {}})
    store.channel("production").unlink()
    store.channel("production").symlink_to(store.wersje / MISSING)
    assert "nie ma w rejestrze" in (check_store(store, ECOSYSTEM_SCOPE)[0].problem or "")


def test_registry_joins_components_and_ecosystem(tmp_path: Path) -> None:
    registry, locks = tmp_path / "releases", tmp_path / "locks"
    for identifier in ("billing", "identity"):
        store = component_store(registry, identifier, locks)
        build_version(store, VERSIONS[0])
        set_channel(store, "internal", VERSIONS[0], wait_s=0)
    (registry / "apps" / "Zly_Katalog").mkdir()
    (registry / "apps" / "plik.txt").write_text("x")
    build_ecosystem(registry, locks, VERSIONS[1], {"components": {}})
    results = check_registry(registry, locks)
    assert [(w.scope, w.version) for w in results] == [
        ("apps/billing", VERSIONS[0]),
        ("apps/identity", VERSIONS[0]),
        (ECOSYSTEM_SCOPE, VERSIONS[1]),
    ]
    assert all(w.ok for w in results)
    assert check_registry(tmp_path / "pusty", locks) == []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
