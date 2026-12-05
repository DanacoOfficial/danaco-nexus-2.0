# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from __future__ import annotations

import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import psycopg
import pytest
from alembic import command
from builder_schema import VERSIONS, create_roles, database
from builder_services import Cluster, ValkeyServer, jwks_server, postgres_cluster
from nexus_builder_api.migrate import build_config

if TYPE_CHECKING:
    from nexus_builder_api.storage.connection import Connection


@pytest.fixture(scope="session")
def cluster(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Cluster]:
    with postgres_cluster(tmp_path_factory.mktemp("postgres")) as running:
        yield running


@pytest.fixture(scope="session")
def database_url(cluster: Cluster) -> str:
    return cluster.conninfo


@pytest.fixture(scope="session")
def jwks_url() -> Iterator[str]:
    with jwks_server() as url:
        yield url


@pytest.fixture
def valkey(tmp_path: Path) -> Iterator[ValkeyServer]:
    server = ValkeyServer(tmp_path)
    server.start()
    yield server
    server.stop()


@pytest.fixture
def blob_store(tmp_path: Path) -> Path:
    directory = tmp_path / "blobs"
    directory.mkdir()
    return directory


@pytest.fixture(scope="session")
def cluster_with_roles(cluster: Cluster) -> Cluster:
    """Klaster z rolami platformy, których wymagają migracje modułu."""
    create_roles(cluster)
    return cluster


@pytest.fixture(scope="module")
def schema_database(cluster_with_roles: Cluster) -> Cluster:
    """Fixture zwraca bazę z zastosowanymi wszystkimi migracjami modułu."""
    created = database(cluster_with_roles, "schema_check")
    command.upgrade(build_config(created.url, VERSIONS), "head")
    return created


@pytest.fixture
def user_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture
def connection(schema_database: Cluster, user_id: uuid.UUID) -> Iterator[Connection]:
    """Fixture otwiera transakcję w roli aplikacji z ustawionym podmiotem i wycofuje ją po
    teście."""
    with psycopg.connect(schema_database.conninfo) as opened:
        opened.execute("SET LOCAL ROLE builder_app")
        opened.execute("SELECT set_config('app.sub', %s, true)", (str(user_id),))
        yield opened
        opened.rollback()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
