from collections.abc import Iterator

import pytest
from alembic import command
from builder_services import Cluster, postgres_cluster
from nexus_workspace_api.migrate import build_config
from workspace_schema import VERSIONS, as_migrator, create_roles, empty_database


@pytest.fixture(scope="session")
def cluster(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Cluster]:
    with postgres_cluster(tmp_path_factory.mktemp("postgres")) as running:
        create_roles(running)
        yield running


@pytest.fixture(scope="module")
def schema_database(cluster: Cluster) -> Cluster:
    """Baza z zastosowanymi wszystkimi migracjami, uruchomionymi przez migratora."""
    created = empty_database(cluster, "schema_check")
    command.upgrade(build_config(as_migrator(created).url, VERSIONS), "head")
    return created
