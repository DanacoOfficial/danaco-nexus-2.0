# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_migrations.py
# Responsibility:   Implements test_migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import subprocess
import sys

import psycopg

from conftest import MIGRATIONS, migrate
from support.postgres import PostgresCluster

OUTBOX_COLUMNS = {
    "id": "uuid", "stream": "text", "envelope": "jsonb", "attempts": "integer",
    "last_error": "text", "created_at": "timestamp with time zone",
    "published_at": "timestamp with time zone",
}  # fmt: skip
PROCESSED_COLUMNS = {
    "group_name": "text",
    "event_id": "uuid",
    "processed_at": "timestamp with time zone",
}


def columns(cluster: PostgresCluster, database: str, table: str) -> dict[str, str]:
    with psycopg.connect(cluster.dsn(database)) as connection:
        rows = connection.execute(
            "SELECT column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = 'app' AND table_name = %s",
            (table,),
        ).fetchall()
    return {name: kind for name, kind in rows}


def test_migration_creates_event_tables_as_in_architecture(
    postgres_cluster: PostgresCluster, database_name: str
) -> None:
    assert columns(postgres_cluster, database_name, "event_outbox") == OUTBOX_COLUMNS
    assert columns(postgres_cluster, database_name, "processed_events") == PROCESSED_COLUMNS
    with psycopg.connect(postgres_cluster.dsn(database_name)) as connection:
        index = connection.execute(
            "SELECT indexdef FROM pg_indexes WHERE schemaname = 'app' "
            "AND indexname = 'event_outbox_pending'"
        ).fetchone()
        key = connection.execute(
            "SELECT string_agg(a.attname, ',' ORDER BY a.attnum) FROM pg_index i "
            "JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey) "
            "WHERE i.indrelid = 'app.processed_events'::regclass AND i.indisprimary"
        ).fetchone()
    assert index is not None and "WHERE (published_at IS NULL)" in index[0]
    assert key == ("group_name,event_id",)


def test_migration_is_repeatable_and_reversible(
    postgres_cluster: PostgresCluster, database_name: str
) -> None:
    migrate(postgres_cluster, database_name)
    environment = {**postgres_cluster.environment(database_name), "PATH": "/usr/bin:/bin"}
    subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            str(MIGRATIONS / "alembic.ini"),
            "downgrade",
            "base",
        ],
        check=True,
        capture_output=True,
        env=environment,
    )
    assert columns(postgres_cluster, database_name, "event_outbox") == {}
    migrate(postgres_cluster, database_name)
    assert columns(postgres_cluster, database_name, "event_outbox") == OUTBOX_COLUMNS

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
