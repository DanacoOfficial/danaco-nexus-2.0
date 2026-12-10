# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/test_migrations.py
# Responsibility:   Implements test_migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Migracje `databases/migrations/chat` tworzą tabele z modelu danych i dają się cofnąć."""

import subprocess
import sys

import psycopg
import pytest

from conftest import MIGRATIONS, migrate
from support.postgres import PostgresCluster

TABLES = {
    "event_outbox", "processed_events", "chat_conversations", "chat_members", "chat_messages",
    "chat_hidden_messages", "chat_read_cursors", "chat_user_settings", "chat_blocks",
    "chat_reports", "chat_sanctions",
}  # fmt: skip


def tables(cluster: PostgresCluster, database: str) -> set[str]:
    with psycopg.connect(cluster.dsn(database)) as connection:
        rows = connection.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'app' "
            "AND table_name <> 'alembic_version'"
        ).fetchall()
    return {row[0] for row in rows}


def test_migration_creates_tables_of_the_data_model(
    postgres_cluster: PostgresCluster, database_name: str
) -> None:
    assert tables(postgres_cluster, database_name) == TABLES


def test_direct_key_and_message_numbers_are_unique(
    postgres_cluster: PostgresCluster, database_name: str
) -> None:
    with psycopg.connect(postgres_cluster.dsn(database_name), autocommit=True) as connection:
        connection.execute(
            "INSERT INTO app.chat_conversations (id, kind, created_by, direct_key) "
            "VALUES ('0193a1b2-0000-7000-8000-000000000001', 'direct', 'a', 'a:b')"
        )
        with pytest.raises(psycopg.errors.UniqueViolation):
            connection.execute(
                "INSERT INTO app.chat_conversations (id, kind, created_by, direct_key) "
                "VALUES ('0193a1b2-0000-7000-8000-000000000002', 'direct', 'b', 'a:b')"
            )
        with pytest.raises(psycopg.errors.CheckViolation):
            connection.execute(
                "INSERT INTO app.chat_conversations (id, kind, created_by) "
                "VALUES ('0193a1b2-0000-7000-8000-000000000003', 'direct', 'a')"
            )
        message = (
            "INSERT INTO app.chat_messages (id, conversation_id, seq, sender_id, client_msg_id) "
            "VALUES (%s, '0193a1b2-0000-7000-8000-000000000001', 1, 'a', %s)"
        )
        connection.execute(message, ("0193a1b2-0000-7000-8000-0000000000a1",
                                     "0193a1b2-0000-7000-8000-0000000000c1"))  # fmt: skip
        with pytest.raises(psycopg.errors.UniqueViolation):
            connection.execute(message, ("0193a1b2-0000-7000-8000-0000000000a2",
                                         "0193a1b2-0000-7000-8000-0000000000c2"))  # fmt: skip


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
    assert tables(postgres_cluster, database_name) == set()
    migrate(postgres_cluster, database_name)
    assert tables(postgres_cluster, database_name) == TABLES


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
