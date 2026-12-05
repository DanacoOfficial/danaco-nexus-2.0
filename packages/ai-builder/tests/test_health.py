# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/test_health.py
# Responsibility:   Implements test_health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import asyncio

import nexus_builder_domain.health as health_module
import pytest
from nexus_builder_domain.health import HealthRegistry


async def _ok() -> None:
    return None


async def _fail() -> None:
    raise ConnectionError("brak połączenia")


async def _hang() -> None:
    await asyncio.sleep(60)


async def test_registry_without_checks_is_ready() -> None:
    registry = HealthRegistry(refresh_seconds=1)
    await registry.refresh()
    assert registry.ready


async def test_registered_check_is_failed_until_first_refresh() -> None:
    registry = HealthRegistry(refresh_seconds=1)
    registry.register("database", _ok)
    assert not registry.ready
    await registry.refresh()
    assert registry.ready


async def test_failed_checks_are_listed_by_name() -> None:
    registry = HealthRegistry(refresh_seconds=1)
    registry.register("database", _ok)
    registry.register("valkey", _fail)
    await registry.refresh()
    assert registry.failed == {"valkey"}


async def test_hanging_check_times_out(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(health_module, "CHECK_TIMEOUT_SECONDS", 0.05)
    registry = HealthRegistry(refresh_seconds=1)
    registry.register("jwks", _hang)
    await registry.refresh()
    assert registry.failed == {"jwks"}


async def test_observer_receives_every_result() -> None:
    seen: dict[str, bool] = {}
    registry = HealthRegistry(refresh_seconds=1, observer=seen.__setitem__)
    registry.register("database", _ok)
    registry.register("valkey", _fail)
    await registry.refresh()
    assert seen == {"database": True, "valkey": False}


async def test_background_refresh_recovers_after_failure() -> None:
    state = {"up": False}

    async def flaky() -> None:
        if not state["up"]:
            raise ConnectionError

    registry = HealthRegistry(refresh_seconds=0.01)
    registry.register("database", flaky)
    await registry.start()
    assert not registry.ready
    state["up"] = True
    await asyncio.sleep(0.1)
    assert registry.ready
    await registry.stop()
    await registry.stop()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
