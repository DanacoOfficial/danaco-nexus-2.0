"""Wspólne fabryki ustawień i aplikacji dla testów szkieletu."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
import pytest_asyncio
from services import Cluster, ValkeyServer, postgres_cluster

if TYPE_CHECKING:
    from nexus_identity.health import HealthRegistry

# Moduły pakietu importuje się wewnątrz fixtur: conftest ładuje się przed startem pomiaru pokrycia
# bramki, więc import na poziomie modułu ukryłby przed nim definicje z pakietu.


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


@pytest.fixture(scope="session")
def cluster(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Cluster]:
    with postgres_cluster(tmp_path_factory.mktemp("postgres")) as running:
        yield running


@pytest.fixture
def valkey(tmp_path: Path) -> Iterator[ValkeyServer]:
    server = ValkeyServer(tmp_path)
    server.start()
    yield server
    server.stop()
