from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from builder_schema import VERSIONS, create_roles, database
from builder_services import Cluster, ValkeyServer, jwks_server, postgres_cluster
from nexus_builder_api.migrate import build_config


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
def platform_roles(cluster: Cluster) -> None:
    create_roles(cluster)


@pytest.fixture(scope="module")
def schema_database(cluster: Cluster, platform_roles: None) -> Cluster:
    """Baza z zastosowanymi wszystkimi migracjami modułu."""
    created = database(cluster, "schema_check")
    command.upgrade(build_config(created.url, VERSIONS), "head")
    return created
