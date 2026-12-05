# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/test_schema_lifecycle.py
# Responsibility:   Implements test_schema_lifecycle.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Cykl życia schematu builder: upgrade head, downgrade base, role platformy."""

import psycopg
import pytest
from alembic import command
from builder_schema import VERSIONS, create_roles, database
from builder_services import Cluster
from nexus_builder_api.migrate import build_config

EXPECTED_TABLES = {
    "app_instance_updates",
    "app_instances",
    "audit_log",
    "blobs",
    "builds",
    "deployments",
    "domains",
    "event_outbox",
    "privacy_requests",
    "processed_events",
    "publish_requests",
    "site_files",
    "site_version_files",
    "site_versions",
    "sites",
    "usage_reports",
    "workspace_links",
}


def _tables(cluster: Cluster) -> set[str]:
    query = (
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'builder' AND table_name <> 'alembic_version'"
    )
    with psycopg.connect(cluster.conninfo) as connection:
        return {row[0] for row in connection.execute(query)}


def test_upgrade_creates_seventeen_tables(schema_database: Cluster) -> None:
    assert _tables(schema_database) == EXPECTED_TABLES


def test_downgrade_to_base_and_upgrade_again_on_empty_database(
    cluster_with_roles: Cluster,
) -> None:
    created = database(cluster_with_roles, "schema_cycle")
    config = build_config(created.url, VERSIONS)
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    assert _tables(created) == set()
    with psycopg.connect(created.conninfo) as connection:
        left = connection.execute(
            "SELECT count(*) FROM pg_policies WHERE schemaname = 'builder'"
        ).fetchone()
        functions = connection.execute(
            "SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace "
            "WHERE n.nspname = 'builder'"
        ).fetchone()
    assert left == (0,)
    assert functions == (0,)
    command.upgrade(config, "head")
    assert _tables(created) == EXPECTED_TABLES


def test_upgrade_without_platform_role_fails_naming_it(cluster: Cluster) -> None:
    create_roles(cluster)
    created = database(cluster, "schema_without_role")
    config = build_config(created.url, VERSIONS)
    command.upgrade(config, "0003")
    _rename_role(cluster, "builder_helper", "builder_helper_missing")
    try:
        with pytest.raises(RuntimeError, match="builder_helper"):
            command.upgrade(config, "head")
    finally:
        _rename_role(cluster, "builder_helper_missing", "builder_helper")


def _rename_role(cluster: Cluster, current: str, new: str) -> None:
    with psycopg.connect(cluster.conninfo, autocommit=True) as connection:
        connection.execute(f"ALTER ROLE {current} RENAME TO {new}")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
