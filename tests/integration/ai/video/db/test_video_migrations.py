# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Migracje schematu media: w górę, w dół i ponownie na czystej bazie."""

from __future__ import annotations

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.engine import Engine

TABLES = {
    "media": {
        "projects",
        "timelines",
        "clips",
        "renders",
        "render_tasks",
        "voice_consents",
        "voices",
        "transcripts",
        "transcript_segments",
        "workspace_links",
        "privacy_requests",
        "audit_log",
        "usage_outbox",
    },
    "app": {"event_outbox", "processed_events"},
}


def _tables(engine: Engine, schema: str) -> set[str]:
    return set(inspect(engine).get_table_names(schema=schema)) - {"alembic_version"}


def test_upgrade_and_downgrade_on_clean_database(alembic_config: Config, engine: Engine) -> None:
    command.upgrade(alembic_config, "head")
    for schema, tables in TABLES.items():
        assert _tables(engine, schema) == tables
    command.downgrade(alembic_config, "base")
    for schema in TABLES:
        assert _tables(engine, schema) == set()
    command.upgrade(alembic_config, "head")
    assert _tables(engine, "media") == TABLES["media"]


def test_upgrade_is_idempotent(alembic_config: Config, engine: Engine) -> None:
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    assert _tables(engine, "media") == TABLES["media"]
