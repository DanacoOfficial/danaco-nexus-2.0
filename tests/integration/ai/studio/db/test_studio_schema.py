# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/studio/db/test_studio_schema.py
# Responsibility:   Implements test_studio_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Schemat studio: migracja w górę i w dół, indeksy, ograniczenia CHECK i klucze obce."""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

SCHEMA = "studio"
TABLES = {"projects", "assets", "renders"}
SHA = "a" * 64
USER = str(uuid.uuid4())


def _tables(engine: Engine) -> set[str]:
    return set(inspect(engine).get_table_names(schema=SCHEMA)) - {"alembic_version"}


def _index_definitions(engine: Engine, table: str) -> dict[str, str]:
    query = text(
        "SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'studio' AND tablename = :t"
    )
    with engine.connect() as connection:
        return {name: definition for name, definition in connection.execute(query, {"t": table})}


def _insert_project(engine: Engine, **overrides: Any) -> str:
    values = {"user_id": USER, "kind": "logo", "title": "Znak", "cloud_path": "Nexus/Studio/Znak"}
    values.update(overrides)
    columns = ", ".join(values)
    placeholders = ", ".join(f":{name}" for name in values)
    with engine.begin() as connection:
        row = connection.execute(
            text(f"INSERT INTO studio.projects ({columns}) VALUES ({placeholders}) RETURNING id"),
            values,
        )
        return str(row.scalar_one())


def _asset_values(**overrides: Any) -> dict[str, Any]:
    values = {
        "user_id": USER, "kind": "source", "origin": "upload", "cloud_path": "Nexus/Studio/a.png",
        "cloud_file_id": uuid.uuid4().hex, "cloud_etag": "e1", "mime": "image/png", "bytes": 10,
        "sha256": SHA,
    }  # fmt: skip
    values.update(overrides)
    return values


def _insert_asset(engine: Engine, **overrides: Any) -> str:
    values = _asset_values(**overrides)
    columns = ", ".join(values)
    placeholders = ", ".join(f":{name}" for name in values)
    with engine.begin() as connection:
        row = connection.execute(
            text(f"INSERT INTO studio.assets ({columns}) VALUES ({placeholders}) RETURNING id"),
            values,
        )
        return str(row.scalar_one())


def _insert_render(engine: Engine, **overrides: Any) -> None:
    values = {
        "user_id": USER,
        "operation": "upscale",
        "request_id": "r1",
        "target": '{"kind": "studio"}',
    }
    values.update(overrides)
    columns = ", ".join(values)
    placeholders = ", ".join(f":{name}" for name in values)
    with engine.begin() as connection:
        connection.execute(
            text(f"INSERT INTO studio.renders ({columns}) VALUES ({placeholders})"), values
        )


@pytest.fixture
def migrated(alembic_config: Config, engine: Engine) -> Engine:
    command.upgrade(alembic_config, "head")
    return engine


def test_upgrade_and_downgrade_on_clean_database(alembic_config: Config, engine: Engine) -> None:
    command.upgrade(alembic_config, "head")
    assert _tables(engine) == TABLES
    command.downgrade(alembic_config, "base")
    assert _tables(engine) == set()
    command.upgrade(alembic_config, "head")
    assert _tables(engine) == TABLES


def test_upgrade_is_idempotent(alembic_config: Config, migrated: Engine) -> None:
    command.upgrade(alembic_config, "head")
    assert _tables(migrated) == TABLES


def test_project_indexes(migrated: Engine) -> None:
    indexes = _index_definitions(migrated, "projects")
    updated = indexes["ix_projects_user_updated"]
    assert "(user_id, updated_at DESC)" in updated
    assert "WHERE (deleted_at IS NULL)" in updated
    assert "(workspace_id)" in indexes["ix_projects_workspace"]


def test_asset_indexes(migrated: Engine) -> None:
    indexes = _index_definitions(migrated, "assets")
    assert "(user_id, project_id)" in indexes["ix_assets_user_project"]
    assert "(user_id, kind)" in indexes["ix_assets_user_kind"]
    assert "(user_id, sha256)" in indexes["ix_assets_sha"]
    cloud = indexes["ux_assets_cloud"]
    assert "UNIQUE" in cloud
    assert "(user_id, cloud_file_id)" in cloud


def test_render_indexes(migrated: Engine) -> None:
    indexes = _index_definitions(migrated, "renders")
    assert "(user_id, created_at DESC)" in indexes["ix_renders_user_created"]
    assert "(status)" in indexes["ix_renders_active"]
    assert "starting" in indexes["ix_renders_active"]
    assert "WHERE (run_id IS NOT NULL)" in indexes["ix_renders_run"]


@pytest.mark.parametrize("kind", ["graphic", "logo", "icon_set", "brand_kit", "photo_edit"])
def test_project_accepts_every_kind(migrated: Engine, kind: str) -> None:
    _insert_project(migrated, kind=kind)


def test_project_rejects_unknown_kind(migrated: Engine) -> None:
    with pytest.raises(IntegrityError, match="ck_projects_kind"):
        _insert_project(migrated, kind="video")


def test_project_rejects_document_version_below_one(migrated: Engine) -> None:
    with pytest.raises(IntegrityError, match="ck_projects_document_version"):
        _insert_project(migrated, document_version=0)


def test_project_defaults(migrated: Engine) -> None:
    project_id = _insert_project(migrated)
    with migrated.connect() as connection:
        row = connection.execute(
            text(
                "SELECT document_version, brief, deleted_at, created_at "
                "FROM studio.projects WHERE id = :i"
            ),
            {"i": project_id},
        ).one()
    assert row.document_version == 1
    assert row.brief == {}
    assert row.deleted_at is None
    assert row.created_at is not None


@pytest.mark.parametrize(
    ("column", "value", "constraint"),
    [
        ("kind", "video", "ck_assets_kind"),
        ("origin", "ftp", "ck_assets_origin"),
        ("sha256", "XYZ", "ck_assets_sha256"),
        ("bytes", -1, "ck_assets_bytes"),
        ("width", 0, "ck_assets_width"),
    ],
)
def test_asset_check_constraints(
    migrated: Engine, column: str, value: Any, constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _insert_asset(migrated, **{column: value})


def test_asset_cloud_file_unique_per_user(migrated: Engine) -> None:
    _insert_asset(migrated, cloud_file_id="f1")
    with pytest.raises(IntegrityError, match="ux_assets_cloud"):
        _insert_asset(migrated, cloud_file_id="f1")
    _insert_asset(migrated, cloud_file_id="f1", user_id=str(uuid.uuid4()))


def test_asset_references_project_and_parent(migrated: Engine) -> None:
    with pytest.raises(IntegrityError, match="fk_assets_project"):
        _insert_asset(migrated, project_id=str(uuid.uuid4()))
    with pytest.raises(IntegrityError, match="fk_assets_parent"):
        _insert_asset(migrated, parent_asset_id=str(uuid.uuid4()))


def test_deleting_parent_asset_detaches_child(migrated: Engine) -> None:
    parent = _insert_asset(migrated)
    child = _insert_asset(migrated, parent_asset_id=parent)
    with migrated.begin() as connection:
        connection.execute(text("DELETE FROM studio.assets WHERE id = :i"), {"i": parent})
        remaining = connection.execute(
            text("SELECT parent_asset_id FROM studio.assets WHERE id = :i"), {"i": child}
        ).scalar_one()
    assert remaining is None


def test_project_cover_must_be_existing_asset(migrated: Engine) -> None:
    with pytest.raises(IntegrityError, match="fk_projects_cover_asset"):
        _insert_project(migrated, cover_asset_id=str(uuid.uuid4()))
    cover = _insert_asset(migrated)
    project = _insert_project(migrated, cover_asset_id=cover)
    with migrated.begin() as connection:
        connection.execute(text("DELETE FROM studio.assets WHERE id = :i"), {"i": cover})
        assert (
            connection.execute(
                text("SELECT cover_asset_id FROM studio.projects WHERE id = :i"), {"i": project}
            ).scalar_one()
            is None
        )


@pytest.mark.parametrize("status", ["starting", "running", "done", "failed", "cancelled"])
def test_render_accepts_every_status(migrated: Engine, status: str) -> None:
    _insert_render(migrated, status=status)


@pytest.mark.parametrize(
    ("column", "value", "constraint"),
    [
        ("status", "queued", "ck_renders_status"),
        ("source_service", "mail", "ck_renders_source_service"),
        ("credits", -1, "ck_renders_credits"),
    ],
)
def test_render_check_constraints(
    migrated: Engine, column: str, value: Any, constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _insert_render(migrated, **{column: value})


def test_render_defaults_and_array_columns(migrated: Engine) -> None:
    _insert_render(migrated)
    with migrated.connect() as connection:
        row = connection.execute(
            text(
                "SELECT status, source_service, credits, input_asset_ids, output_asset_ids "
                "FROM studio.renders"
            )
        ).one()
    assert (row.status, row.source_service, row.credits) == ("starting", "studio", 0)
    assert row.input_asset_ids == [] and row.output_asset_ids == []


def test_render_references_project(migrated: Engine) -> None:
    with pytest.raises(IntegrityError, match="fk_renders_project"):
        _insert_render(migrated, project_id=str(uuid.uuid4()))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
