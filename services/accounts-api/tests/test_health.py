# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/test_health.py
# Responsibility:   Implements test_health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rejestr kontroli: odświeżanie w tle, grupy lekka i ciężka, obserwator metryk."""

import asyncio
import dataclasses

import pytest

import nexus_identity.health as module
from nexus_identity.health import CheckKind, CheckResult, HealthRegistry


async def passing() -> None:
    return None


async def failing() -> None:
    raise ConnectionError("brak")


async def hanging() -> None:
    await asyncio.sleep(60)


async def test_check_is_failed_until_first_refresh() -> None:
    registry = HealthRegistry(refresh_seconds=10)
    registry.register("database", passing)
    assert not registry.ready(CheckKind.LIGHT)
    await registry.refresh()
    assert registry.ready(CheckKind.LIGHT)


async def test_heavy_report_includes_light_checks_but_not_the_reverse() -> None:
    registry = HealthRegistry(refresh_seconds=10)
    registry.register("database", passing)
    registry.register("migrations", failing, CheckKind.HEAVY)
    await registry.refresh()
    assert registry.report(CheckKind.LIGHT) == [CheckResult("database", True)]
    assert registry.report(CheckKind.HEAVY) == [
        CheckResult("database", True),
        CheckResult("migrations", False),
    ]
    assert registry.ready(CheckKind.LIGHT)
    assert not registry.ready(CheckKind.HEAVY)


async def test_slow_check_counts_as_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, "CHECK_TIMEOUT_SECONDS", 0.05)
    registry = HealthRegistry(refresh_seconds=10)
    registry.register("valkey", hanging)
    await registry.refresh()
    assert not registry.ready(CheckKind.LIGHT)


async def test_observer_receives_every_result() -> None:
    seen: dict[str, bool] = {}
    registry = HealthRegistry(refresh_seconds=10, observer=lambda name, ok: seen.update({name: ok}))
    registry.register("database", passing)
    registry.register("valkey", failing)
    await registry.refresh()
    assert seen == {"database": True, "valkey": False}


async def test_background_loop_recovers_and_stops() -> None:
    state = {"up": False}

    async def toggled() -> None:
        if not state["up"]:
            raise ConnectionError("brak")

    registry = HealthRegistry(refresh_seconds=0.02)
    registry.register("valkey", toggled)
    await registry.start()
    assert not registry.ready(CheckKind.LIGHT)
    state["up"] = True
    for _ in range(100):
        if registry.ready(CheckKind.LIGHT):
            break
        await asyncio.sleep(0.02)
    assert registry.ready(CheckKind.LIGHT)
    await registry.stop()
    await registry.stop()


async def test_check_slower_than_two_seconds_counts_as_failure() -> None:
    async def slow() -> None:
        await asyncio.sleep(2.5)

    registry = HealthRegistry(refresh_seconds=10)
    registry.register("database", slow)
    await registry.refresh()
    assert not registry.ready(CheckKind.LIGHT)


async def test_stop_without_start_does_nothing() -> None:
    registry = HealthRegistry(refresh_seconds=10)
    registry.register("database", passing)
    await registry.stop()
    await registry.start()
    assert registry.ready(CheckKind.LIGHT)
    await registry.stop()


def test_registry_state_is_not_constructor_argument() -> None:
    with pytest.raises(TypeError):
        HealthRegistry(10, None, {})  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        HealthRegistry(10, None, _failed=set())  # type: ignore[call-arg]


def test_check_result_is_immutable() -> None:
    result = CheckResult("database", True)
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.ok = False  # type: ignore[misc]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
