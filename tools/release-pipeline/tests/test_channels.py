# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_channels.py
# Responsibility:   Implements test_channels.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Promocje i cofnięcia kanału na magazynie próbnym (scenariusze ze skryptów wydań)."""

from __future__ import annotations

import pytest

from conftest import WERSJE as VERSIONS
from nexus_releases.channels import current_version, previous_versions, rollback, set_channel
from nexus_releases.errors import LockBusy, UsageError, VersionNotFound
from nexus_releases.lock import Lock
from nexus_releases.storage import Store


def numbered(store: Store, channel: str) -> dict[str, str]:
    directory = store.previous_directory(channel)
    return {
        entry.name: entry.resolve().name
        for entry in sorted(directory.glob("[0-9]*"))
        if entry.is_symlink()
    }


def test_seven_promotions_leave_five_previous(store: Store) -> None:
    for version in VERSIONS[:7]:
        set_channel(store, "internal", version, wait_s=0)
    assert current_version(store, "internal") == VERSIONS[6]
    # Pierwsza promowana (Z[0]) wypadła jako szósta.
    assert numbered(store, "internal") == {
        "1": VERSIONS[5],
        "2": VERSIONS[4],
        "3": VERSIONS[3],
        "4": VERSIONS[2],
        "5": VERSIONS[1],
    }
    # Dowiązania bezwzględne do katalogów wersji; nic nie jest kopiowane.
    channel = store.channel("internal")
    assert channel.resolve() == (store.wersje / VERSIONS[6]).resolve()


def test_set_returns_previous_and_is_idempotent(store: Store) -> None:
    assert set_channel(store, "staging", VERSIONS[0], wait_s=0) is None
    assert set_channel(store, "staging", VERSIONS[1], wait_s=0) == VERSIONS[0]
    assert set_channel(store, "staging", VERSIONS[1], wait_s=0) == VERSIONS[1]
    assert previous_versions(store, "staging") == [VERSIONS[0]]


def test_component_channels_have_separate_previous_lists(store: Store) -> None:
    set_channel(store, "staging", VERSIONS[0], wait_s=0)
    set_channel(store, "staging", VERSIONS[1], wait_s=0)
    set_channel(store, "internal", VERSIONS[0], wait_s=0)
    assert previous_versions(store, "internal") == []
    assert previous_versions(store, "staging") == [VERSIONS[0]]


def test_repeated_promotion_of_older_version_removes_it_from_list(store: Store) -> None:
    for version in (VERSIONS[0], VERSIONS[1], VERSIONS[2], VERSIONS[0]):
        set_channel(store, "internal", version, wait_s=0)
    assert current_version(store, "internal") == VERSIONS[0]
    assert previous_versions(store, "internal") == [VERSIONS[2], VERSIONS[1]]


def test_rollbacks_shift_list_and_do_not_return_to_broken(store: Store) -> None:
    for version in VERSIONS[:7]:
        set_channel(store, "internal", version, wait_s=0)

    assert rollback(store, "internal", 1, wait_s=0) == (VERSIONS[6], VERSIONS[5])
    assert current_version(store, "internal") == VERSIONS[5]
    assert numbered(store, "internal") == {"1": VERSIONS[4], "2": VERSIONS[3], "3": VERSIONS[2], "4": VERSIONS[1]}

    # Cel to internal-previous/2 (Z[3]); przeskoczona Z[4] i wycofana Z[5] wypadają z listy.
    rollback(store, "internal", 2, wait_s=0)
    assert current_version(store, "internal") == VERSIONS[3]
    assert numbered(store, "internal") == {"1": VERSIONS[2], "2": VERSIONS[1]}

    # Numer spoza listy nic nie zmienia.
    with pytest.raises(VersionNotFound, match="nr 3"):
        rollback(store, "internal", 3, wait_s=0)
    assert current_version(store, "internal") == VERSIONS[3]

    # Promocja wskazanej wersji dopisuje wycofaną na początek listy.
    set_channel(store, "internal", VERSIONS[7], wait_s=0)
    assert numbered(store, "internal") == {"1": VERSIONS[3], "2": VERSIONS[2], "3": VERSIONS[1]}


@pytest.mark.parametrize("numer", [0, 6, -1])
def test_previous_number_out_of_range(store: Store, numer: int) -> None:
    with pytest.raises(UsageError):
        rollback(store, "internal", numer, wait_s=0)


def test_rollback_without_saved_previous(store: Store) -> None:
    set_channel(store, "internal", VERSIONS[0], wait_s=0)
    with pytest.raises(VersionNotFound):
        rollback(store, "internal", 1, wait_s=0)
    assert current_version(store, "internal") == VERSIONS[0]


def test_rollback_to_removed_version_changes_nothing(store: Store) -> None:
    for version in VERSIONS[:3]:
        set_channel(store, "internal", version, wait_s=0)
    (store.wersje / VERSIONS[1] / "files").rmdir()
    (store.wersje / VERSIONS[1]).rmdir()
    with pytest.raises(VersionNotFound):
        rollback(store, "internal", 1, wait_s=0)
    assert current_version(store, "internal") == VERSIONS[2]


def test_set_nonexistent_version_and_unknown_channel(store: Store) -> None:
    with pytest.raises(VersionNotFound):
        set_channel(store, "internal", "20300101-000000-deadbeef", wait_s=0)
    with pytest.raises(UsageError):
        set_channel(store, "test", VERSIONS[0], wait_s=0)
    assert current_version(store, "internal") is None


def test_busy_lock_refuses_and_leaves_channel_unchanged(store: Store) -> None:
    set_channel(store, "internal", VERSIONS[0], wait_s=0)
    # Blokada składnika jest wspólna dla obu kanałów: trzyma ją przestawienie `staging`.
    with Lock(store.lock_path("staging"), wait_s=0):
        with pytest.raises(LockBusy):
            set_channel(store, "internal", VERSIONS[1], wait_s=0.2)
        with pytest.raises(LockBusy):
            rollback(store, "internal", 1, wait_s=0.2)
    assert current_version(store, "internal") == VERSIONS[0]


def test_automatic_rollback_inherits_promotion_lock(store: Store) -> None:
    set_channel(store, "internal", VERSIONS[0], wait_s=0)
    path = store.lock_path("internal")
    with Lock(path, wait_s=0) as promotion:
        set_channel(store, "internal", VERSIONS[1], lock=promotion, wait_s=0)
        # Gdy test dymny nie przejdzie, następuje cofnięcie w tym samym przebiegu, bez
        # zakleszczenia.
        assert rollback(store, "internal", 1, lock=promotion, wait_s=0) == (VERSIONS[1], VERSIONS[0])
        assert promotion.held
        # Cały czas nikt inny nie wejdzie.
        with pytest.raises(LockBusy):
            Lock(path, wait_s=0.1).acquire()
    assert current_version(store, "internal") == VERSIONS[0]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
