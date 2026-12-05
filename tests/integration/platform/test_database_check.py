# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/platform/test_database_check.py
# Responsibility:   Implements test_database_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola `rola bazy` na klastrze próbnym: stan zgodny daje listę pustą, odchylenia są nazwane."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from platform_server.database_check import check_cluster
from platform_server.database_clusters import CLUSTERS, cluster_databases
from platform_server.database_psql import Connection, run_sql
from platform_server.database_sql import create_component_database
from sandbox_cluster import AVAILABLE, sandbox_cluster, sandbox_registry

pytestmark = pytest.mark.skipif(not AVAILABLE, reason="brak programów PostgreSQL 18")

CLUSTER = CLUSTERS["przedsionki"]
REGISTRY = sandbox_registry(CLUSTER)


@pytest.fixture
def admin() -> Iterator[Connection]:
    with sandbox_cluster(CLUSTER, port=54398) as connection:
        yield connection


def test_cluster_without_components_is_consistent(admin: Connection) -> None:
    assert check_cluster(admin, REGISTRY, CLUSTER) == []


def test_cluster_with_component_is_consistent(admin: Connection) -> None:
    create_component_database(admin, cluster_databases(REGISTRY, CLUSTER)[0])
    assert check_cluster(admin, REGISTRY, CLUSTER) == []


def test_detects_superuser_with_login(admin: Connection) -> None:
    run_sql(admin, "CREATE ROLE intruz LOGIN SUPERUSER")
    assert check_cluster(admin, REGISTRY, CLUSTER) == [
        "superużytkownik z logowaniem poza kontem klastra: intruz"
    ]


def test_detects_privileged_role_and_role_outside_registry(admin: Connection) -> None:
    run_sql(admin, "CREATE ROLE nexus_obca_app LOGIN CREATEDB")
    problems = check_cluster(admin, REGISTRY, CLUSTER)
    assert "rola z uprawnieniami administracyjnymi: nexus_obca_app" in problems
    assert "rola poza rejestrem: nexus_obca_app" in problems


def test_detects_database_outside_registry(admin: Connection) -> None:
    run_sql(admin, "CREATE DATABASE nexus_obca")
    assert check_cluster(admin, REGISTRY, CLUSTER) == ["baza poza rejestrem: nexus_obca"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
