# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_storage.py
# Responsibility:   Implements test_storage.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Układ rejestru: ścieżki, blokady i walidacja nazw."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import WERSJE
from nexus_releases.errors import UsageError, VersionNotFound
from nexus_releases.storage import (
    Store,
    component_store,
    ecosystem_store,
    valid_version,
)


def test_component_store_shares_one_lock_between_channels(tmp_path: Path) -> None:
    store = component_store(tmp_path / "releases", "identity", tmp_path / "locks")
    assert store.wersje == tmp_path / "releases" / "apps" / "identity" / "versions"
    assert store.channel("internal").name == "internal"
    assert store.previous_directory("staging").name == "staging-previous"
    expected = tmp_path / "locks" / "staging" / "identity.lock"
    assert store.lock_path("staging") == expected
    assert store.lock_path("internal") == expected


def test_ecosystem_store_has_lock_per_channel(tmp_path: Path) -> None:
    store = ecosystem_store(tmp_path / "releases", tmp_path / "locks")
    assert store.channels == tmp_path / "releases" / "ecosystem" / "channels"
    assert store.lock_path("test") == tmp_path / "locks" / "test.lock"
    assert store.lock_path("production") == tmp_path / "locks" / "production.lock"


@pytest.mark.parametrize("identifier", ["", "../x", "Identity", "a b", "1abc"])
def test_invalid_component_identifier(tmp_path: Path, identifier: str) -> None:
    with pytest.raises(UsageError):
        component_store(tmp_path, identifier, tmp_path)


def test_unknown_channel_is_usage_error(store: Store) -> None:
    with pytest.raises(UsageError, match="production"):
        store.channel("production")


@pytest.mark.parametrize(
    ("name", "valid"),
    [
        ("20261118-142233-9c0d11aa", True),
        ("20261118-142233-9c0d11a", True),
        ("20261118-142233-9C0D11AA", False),
        ("../20261118-142233-9c0d11aa", False),
        ("20261118-142233-9c0d11aa.tmp", False),
        ("", False),
    ],
)
def test_valid_version(name: str, valid: bool) -> None:
    assert valid_version(name) is valid


def test_verify_version(store: Store) -> None:
    assert store.verify_version(WERSJE[0]) == store.wersje / WERSJE[0]
    with pytest.raises(VersionNotFound):
        store.verify_version("20300101-000000-deadbeef")
    with pytest.raises(UsageError):
        store.verify_version("../../etc")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
