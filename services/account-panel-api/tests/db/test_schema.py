# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/tests/db/test_schema.py
# Responsibility:   Implements test_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Migracje, role i ograniczenia modelu danych na PostgreSQL 18."""

import uuid
from collections.abc import Callable
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from home_api.db.base import Base
from sqlalchemy.ext.asyncio import create_async_engine

from .conftest import APP_ROLE, MIGRATOR_ROLE, Cluster, Database

GOLDEN = Path(__file__).parent / "golden"
SUB = "00000000-0000-0000-0000-000000000001"
TABLES = {
    "account_notice", "account_profile", "alembic_version", "app_maintenance", "app_settings",
    "app_settings_schema", "app_tile_layout", "event_outbox", "export_part", "idempotency_record",
    "onboarding_state", "onboarding_step", "processed_events", "share_item", "shared_preferences",
}  # fmt: skip


def tables(database: Database) -> set[str]:
    rows = database.query("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
    return set(rows.split())


def insert_preferences(database: Database, **values: str) -> str:
    columns = ", ".join(["sub", "updated_by", *values])
    literals = ", ".join([f"'{SUB}'", "'home'", *[f"'{value}'" for value in values.values()]])
    sql = f"INSERT INTO shared_preferences ({columns}) VALUES ({literals})"
    return database.failure(sql, APP_ROLE)


def test_upgrade_creates_all_tables(migrated: Database) -> None:
    assert tables(migrated) == TABLES


def test_downgrade_base_removes_all_tables(migrated: Database) -> None:
    migrated.alembic("downgrade", "base")
    assert tables(migrated) == {"alembic_version"}
    migrated.alembic("upgrade", "head")
    assert tables(migrated) == TABLES


@pytest.mark.parametrize("name", ["nexus_home", "nexus_home_przedsionek", "nexus_home_test"])
def test_each_environment_database_can_be_migrated(
    new_database: Callable[[str | None], Database], name: str
) -> None:
    database = new_database(name)
    database.alembic("upgrade", "head")
    assert tables(database) == TABLES


async def test_models_match_migrations(migrated: Database) -> None:
    engine = create_async_engine(migrated.cluster.migrator_url(migrated.name))
    async with engine.connect() as connection:
        diff = await connection.run_sync(
            lambda sync: compare_metadata(
                MigrationContext.configure(
                    sync,
                    opts={
                        "include_schemas": True,
                        "include_name": lambda name, type_, _parents: (
                            name in {None, "notifications"} if type_ == "schema" else True
                        ),
                    },
                ),
                Base.metadata,
            )
        )
    await engine.dispose()
    assert diff == []


@pytest.mark.parametrize("role", [APP_ROLE, MIGRATOR_ROLE])
def test_role_has_no_elevated_privileges(cluster: Cluster, role: str) -> None:
    cluster.create_roles_and_database("nexus_home_roles")
    flags = cluster.query(
        "SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication FROM pg_roles "
        f"WHERE rolname = '{role}'"
    )
    cluster.query('DROP DATABASE "nexus_home_roles" WITH (FORCE)')
    assert flags == "f|f|f|f"


def test_roles_script_is_repeatable(migrated: Database) -> None:
    migrated.cluster.create_roles_and_database(migrated.name)
    assert tables(migrated) == TABLES


def test_app_role_has_no_ddl(migrated: Database) -> None:
    assert "permission denied" in migrated.failure("CREATE TABLE intruder (id int)", APP_ROLE)
    assert "must be owner" in migrated.failure("DROP TABLE account_profile", APP_ROLE)
    assert "must be owner" in migrated.failure(
        "ALTER TABLE account_profile ADD COLUMN extra int", APP_ROLE
    )


def test_app_role_has_dml_on_all_tables(migrated: Database) -> None:
    migrated.query(
        f"INSERT INTO account_profile (sub, company) VALUES ('{SUB}', 'Firma')", APP_ROLE
    )
    migrated.query("UPDATE account_profile SET company = 'Inna'", APP_ROLE)
    assert migrated.query("SELECT company FROM account_profile", APP_ROLE) == "Inna"
    migrated.query("DELETE FROM account_profile", APP_ROLE)


def test_migrator_can_run_ddl_on_its_database(migrated: Database) -> None:
    migrated.query("CREATE TABLE temporary_check (id int)", MIGRATOR_ROLE)
    assert "temporary_check" in tables(migrated)


def test_theme_accepts_dark_and_rejects_other_values(migrated: Database) -> None:
    migrated.query(
        f"INSERT INTO shared_preferences (sub, theme, updated_by) VALUES ('{SUB}', 'dark', 'home')",
        APP_ROLE,
    )
    for theme in ("amoled", "midnight"):
        error = insert_preferences(migrated, theme=theme)
        assert "ck_shared_preferences_theme" in error


def test_language_accepts_pl_and_en_and_rejects_de(migrated: Database) -> None:
    migrated.query(
        f"INSERT INTO shared_preferences (sub, language, updated_by) VALUES ('{SUB}', 'en', 'home')",
        APP_ROLE,
    )
    assert "ck_shared_preferences_language" in insert_preferences(migrated, language="de")


def test_preferences_defaults(migrated: Database) -> None:
    migrated.query(
        f"INSERT INTO shared_preferences (sub, updated_by) VALUES ('{SUB}', 'home')", APP_ROLE
    )
    row = migrated.query(
        "SELECT theme, language, time_zone, start_app, date_format, week_start, version, "
        "reduced_motion, single_key_shortcuts, notifications FROM shared_preferences"
    )
    assert row == "system|pl|Europe/Warsaw|home|dd.mm.rrrr|1|1|f|t|{}"


@pytest.mark.parametrize(
    ("column", "value"),
    [("date_format", "dd/mm/yyyy"), ("week_start", "2")],
)
def test_preferences_reject_unknown_formats(migrated: Database, column: str, value: str) -> None:
    sql = f"INSERT INTO shared_preferences (sub, updated_by, {column}) VALUES ('{SUB}', 'home', '{value}')"
    assert f"ck_shared_preferences_{column}" in migrated.failure(sql, APP_ROLE)


def test_event_outbox_columns(migrated: Database) -> None:
    rows = migrated.query(
        "SELECT column_name FROM information_schema.columns WHERE table_name = 'event_outbox'"
    )
    assert set(rows.split()) == {
        "id", "stream", "envelope", "attempts", "last_error", "created_at", "published_at",
    }  # fmt: skip


def test_event_outbox_has_partial_index_on_unpublished(migrated: Database) -> None:
    definition = migrated.query(
        "SELECT indexdef FROM pg_indexes WHERE indexname = 'ix_event_outbox_unpublished'"
    )
    assert "WHERE (published_at IS NULL)" in definition


def test_app_settings_size_is_limited(migrated: Database) -> None:
    template = "INSERT INTO app_settings (sub, app_id, schema_version, settings) VALUES "
    migrated.query(f"{template}('{SUB}', 'ai', 1, '{{\"a\": 1}}')", APP_ROLE)
    oversized = '{"a": "' + "x" * 16384 + '"}'
    error = migrated.failure(f"{template}('{SUB}', 'mail', 1, '{oversized}')", APP_ROLE)
    assert "ck_app_settings_settings_size" in error


def test_tile_position_is_unique_per_account_but_checked_at_commit(migrated: Database) -> None:
    migrated.query(
        "INSERT INTO app_tile_layout (sub, app_id, position) "
        f"VALUES ('{SUB}', 'ai', 1), ('{SUB}', 'mail', 2)",
        APP_ROLE,
    )
    swap = (
        "BEGIN; UPDATE app_tile_layout SET position = 3 - position; COMMIT; "
        "SELECT app_id FROM app_tile_layout ORDER BY position"
    )
    assert migrated.query(swap, APP_ROLE).split()[-2:] == ["mail", "ai"]
    duplicate = f"INSERT INTO app_tile_layout (sub, app_id, position) VALUES ('{SUB}', 'cloud', 1)"
    assert "uq_app_tile_layout_sub_position" in migrated.failure(duplicate, APP_ROLE)


@pytest.mark.parametrize(
    ("table", "values", "constraint"),
    [
        ("onboarding_state", "'{sub}', 'finished'", "ck_onboarding_state_stage"),
        ("export_part", "'{id}', '{sub}', 'done'", "ck_export_part_status"),
        ("account_notice", "'{id}', '{sub}', 'unknown'", "ck_account_notice_kind"),
    ],
)
def test_enumerated_columns_reject_unknown_values(
    migrated: Database, table: str, values: str, constraint: str
) -> None:
    columns = {
        "onboarding_state": "sub, stage",
        "export_part": "export_id, sub, status",
        "account_notice": "id, sub, kind",
    }[table]
    literal = values.format(sub=SUB, id=uuid.uuid4())
    error = migrated.failure(f"INSERT INTO {table} ({columns}) VALUES ({literal})", APP_ROLE)
    assert constraint in error


def test_notice_source_event_is_unique(migrated: Database) -> None:
    event = uuid.uuid4()
    template = (
        "INSERT INTO account_notice (id, sub, kind, source_event_id) "
        f"VALUES ('{{id}}', '{SUB}', 'migrated', '{event}')"
    )
    migrated.query(template.format(id=uuid.uuid4()), APP_ROLE)
    error = migrated.failure(template.format(id=uuid.uuid4()), APP_ROLE)
    assert "uq_account_notice_source_event_id" in error


COLUMNS_SQL = """
SELECT table_name, column_name, data_type, coalesce(character_maximum_length::text, ''),
       is_nullable, coalesce(column_default, '')
FROM information_schema.columns
WHERE table_schema = 'public' AND table_name <> 'alembic_version'
ORDER BY table_name, ordinal_position
"""
PRIMARY_KEYS_SQL = """
SELECT t.relname, string_agg(a.attname, ',' ORDER BY k.ord)
FROM pg_index i
JOIN pg_class t ON t.oid = i.indrelid
JOIN pg_namespace n ON n.oid = t.relnamespace AND n.nspname = 'public'
JOIN LATERAL unnest(i.indkey) WITH ORDINALITY k(attnum, ord) ON true
JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = k.attnum
WHERE i.indisprimary AND t.relname <> 'alembic_version'
GROUP BY t.relname ORDER BY t.relname
"""


def test_columns_match_architecture(migrated: Database) -> None:
    expected = (GOLDEN / "columns.txt").read_text().strip()
    assert migrated.query(COLUMNS_SQL) == expected


def test_primary_keys_match_architecture(migrated: Database) -> None:
    expected = (GOLDEN / "primary_keys.txt").read_text().strip()
    assert migrated.query(PRIMARY_KEYS_SQL) == expected

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
