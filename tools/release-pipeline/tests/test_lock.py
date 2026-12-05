# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_lock.py
# Responsibility:   Implements test_lock.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Blokada kanału: ograniczone oczekiwanie, zwalnianie i dziedziczenie."""

from __future__ import annotations

import threading
import time
from pathlib import Path

import pytest

from nexus_releases.errors import LockBusy, UsageError
from nexus_releases.lock import (
    DEFAULT_WAIT_S,
    WAIT_VARIABLE,
    Lock,
    under_lock,
    wait_time,
)


def test_wait_time_default_and_from_variable() -> None:
    assert wait_time({}) == DEFAULT_WAIT_S == 900
    assert wait_time({WAIT_VARIABLE: ""}) == DEFAULT_WAIT_S
    assert wait_time({WAIT_VARIABLE: "2.5"}) == 2.5


@pytest.mark.parametrize("value", ["abc", "-1"])
def test_wait_time_rejects_invalid_values(value: str) -> None:
    with pytest.raises(UsageError, match=WAIT_VARIABLE):
        wait_time({WAIT_VARIABLE: value})


def test_wait_time_reads_process_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(WAIT_VARIABLE, "7")
    assert Lock(Path("/nieistotna")).wait_s == 7


def test_busy_lock_ends_after_limit(tmp_path: Path) -> None:
    path = tmp_path / "locks" / "staging" / "identity.lock"
    with Lock(path, wait_s=5) as first:
        assert first.held
        start = time.monotonic()
        with pytest.raises(LockBusy, match="identity.lock"):
            Lock(path, wait_s=0.3).acquire()
        assert 0.3 <= time.monotonic() - start < 3
    assert not first.held
    with Lock(path, wait_s=0):
        pass


def test_waiting_process_takes_lock_after_release(tmp_path: Path) -> None:
    path = tmp_path / "k.lock"
    first = Lock(path, wait_s=5)
    first.acquire()
    release = threading.Timer(0.3, first.release)
    release.start()
    with Lock(path, wait_s=5) as second:
        assert second.held
    release.join()


def test_reacquiring_same_object_is_usage_error(tmp_path: Path) -> None:
    with Lock(tmp_path / "k.lock", wait_s=0) as lock, pytest.raises(UsageError):
        lock.acquire()


def test_under_lock_without_inheritance_acquires_and_releases(tmp_path: Path) -> None:
    path = tmp_path / "k.lock"
    with under_lock(path, 0) as lock:
        assert lock.held
    assert not lock.held


def test_under_lock_inherits_held_instead_of_taking_second(tmp_path: Path) -> None:
    path = tmp_path / "k.lock"
    with Lock(path, wait_s=0) as promotion:
        with under_lock(path, 0, inherited=promotion) as rollback:
            assert rollback is promotion
        # Dziedziczący nie zwalnia cudzej blokady.
        assert promotion.held


def test_under_lock_rejects_foreign_or_released_lock(tmp_path: Path) -> None:
    other = Lock(tmp_path / "inna.lock", wait_s=0)
    with pytest.raises(UsageError), under_lock(tmp_path / "k.lock", 0, inherited=other):
        pass
    with other, pytest.raises(UsageError), under_lock(tmp_path / "k.lock", 0, inherited=other):
        pass

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
