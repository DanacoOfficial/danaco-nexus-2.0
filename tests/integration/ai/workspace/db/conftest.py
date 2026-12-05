# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/workspace/db/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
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
    """Fixture zwraca bazę z zastosowanymi wszystkimi migracjami, uruchomionymi przez migratora."""
    created = empty_database(cluster, "schema_check")
    command.upgrade(build_config(as_migrator(created).url, VERSIONS), "head")
    return created

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
