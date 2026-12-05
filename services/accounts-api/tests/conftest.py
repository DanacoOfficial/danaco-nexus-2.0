# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wspólne fabryki ustawień i aplikacji dla testów szkieletu."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import pytest_asyncio

if TYPE_CHECKING:
    from fastapi import FastAPI

    from nexus_identity.health import HealthRegistry
    from nexus_identity.metrics import Metrics

# Moduły pakietu importuje się wewnątrz fixtur: conftest ładuje się przed startem pomiaru pokrycia
# kontroli jakości, więc import na poziomie modułu ukryłby przed nim definicje z pakietu.


async def _passes() -> None:
    return None


async def _fails() -> None:
    raise ConnectionError("brak połączenia")


@pytest_asyncio.fixture
async def healthy_registry() -> HealthRegistry:
    from nexus_identity.health import CheckKind, HealthRegistry

    registry = HealthRegistry(refresh_seconds=10)
    registry.register("database", _passes)
    registry.register("valkey", _passes)
    registry.register("migrations", _passes, CheckKind.HEAVY)
    await registry.refresh()
    return registry


@pytest_asyncio.fixture
async def broken_registry() -> HealthRegistry:
    from nexus_identity.health import CheckKind, HealthRegistry

    registry = HealthRegistry(refresh_seconds=10)
    registry.register("database", _passes)
    registry.register("valkey", _passes)
    registry.register("migrations", _fails, CheckKind.HEAVY)
    await registry.refresh()
    return registry


@pytest.fixture
def metrics() -> Metrics:
    from nexus_identity.metrics import Metrics

    return Metrics.create("0.1.0", "api", "test")


@pytest.fixture
def public_app(healthy_registry: HealthRegistry, metrics: Metrics) -> FastAPI:
    from settings import make_settings

    from nexus_identity.app import create_public_app

    return create_public_app(make_settings(), healthy_registry, metrics)


@pytest.fixture
def internal_app(healthy_registry: HealthRegistry, metrics: Metrics) -> FastAPI:
    from settings import make_settings

    from nexus_identity.app import create_internal_app

    return create_internal_app(make_settings(), healthy_registry, metrics)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
