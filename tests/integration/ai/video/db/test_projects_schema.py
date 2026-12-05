# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/video/db/test_projects_schema.py
# Responsibility:   Implements test_projects_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tabele projects, timelines i clips: indeksy, ograniczenia CHECK, klucze obce i kaskady."""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

USER = str(uuid.uuid4())
CLOUD_FOLDER = "Nexus/Video/spot-1a2b/"
Insert = Callable[..., Any]


def _project(insert: Insert, **overrides: Any) -> str:
    values: dict[str, Any] = {
        "user_id": USER, "kind": "video", "title": "Spot", "aspect": "16:9", "width": 1920,
        "height": 1080, "fps": 30, "cloud_folder": CLOUD_FOLDER,
    }  # fmt: skip
    values.update(overrides)
    return str(insert("media.projects", "id", **values))


def _clip(insert: Insert, project_id: str, **overrides: Any) -> str:
    values: dict[str, Any] = {
        "project_id": project_id, "user_id": USER, "source": "cloud", "media_kind": "video",
    }  # fmt: skip
    values.update(overrides)
    return str(insert("media.clips", "id", **values))


def test_project_indexes(index_definitions: Callable[[str, str], dict[str, str]]) -> None:
    updated = index_definitions("media", "projects")["ix_projects_user_updated"]
    assert "(user_id, updated_at DESC)" in updated
    assert "WHERE (deleted_at IS NULL)" in updated


def test_project_accepts_video_and_rejects_audio_in_video_database(insert: Insert) -> None:
    _project(insert)
    with pytest.raises(IntegrityError, match="ck_projects_kind"):
        _project(insert, kind="audio")


@pytest.mark.parametrize(
    "overrides",
    [{"aspect": None}, {"width": 0}, {"height": 0}, {"fps": 0}],
)
def test_video_project_requires_format(insert: Insert, overrides: dict[str, Any]) -> None:
    with pytest.raises(IntegrityError, match="ck_projects_video_format"):
        _project(insert, **overrides)


def test_project_rejects_timeline_version_below_one(insert: Insert) -> None:
    with pytest.raises(IntegrityError, match="ck_projects_timeline_version"):
        _project(insert, timeline_version=0)


def test_project_defaults(insert: Insert, migrated: Engine) -> None:
    project_id = _project(insert)
    with migrated.connect() as connection:
        row = connection.execute(
            text(
                "SELECT timeline_version, deleted_at, created_at, updated_at, org_id "
                "FROM media.projects WHERE id = :i"
            ),
            {"i": project_id},
        ).one()
    assert row.timeline_version == 1
    assert row.deleted_at is None and row.org_id is None
    assert row.created_at is not None and row.updated_at is not None


def test_timeline_requires_project_and_object_document(insert: Insert) -> None:
    values = {"version": 1, "doc": json.dumps({"tracks": []}), "schema_version": 1}
    with pytest.raises(IntegrityError, match="fk_timelines_project"):
        insert("media.timelines", project_id=str(uuid.uuid4()), created_by=USER, **values)
    project_id = _project(insert)
    with pytest.raises(IntegrityError, match="ck_timelines_doc_object"):
        insert(
            "media.timelines", project_id=project_id, created_by=USER,
            version=1, doc="[]", schema_version=1,
        )  # fmt: skip
    insert("media.timelines", project_id=project_id, created_by=USER, **values)
    with pytest.raises(IntegrityError, match="timelines_pkey"):
        insert("media.timelines", project_id=project_id, created_by=USER, **values)
    insert("media.timelines", project_id=project_id, created_by=USER, **{**values, "version": 2})


def test_timeline_version_must_be_positive(insert: Insert) -> None:
    project_id = _project(insert)
    with pytest.raises(IntegrityError, match="ck_timelines_version"):
        insert(
            "media.timelines", project_id=project_id, created_by=USER,
            version=0, doc="{}", schema_version=1,
        )  # fmt: skip


def test_clip_indexes(index_definitions: Callable[[str, str], dict[str, str]]) -> None:
    indexes = index_definitions("media", "clips")
    assert "(project_id)" in indexes["ix_clips_project"]
    assert "(user_id, cloud_file_id)" in indexes["ix_clips_cloud"]


@pytest.mark.parametrize(
    ("column", "value", "constraint"),
    [
        ("source", "ftp", "ck_clips_source"),
        ("media_kind", "gif", "ck_clips_media_kind"),
        ("status", "queued", "ck_clips_status"),
        ("duration_ms", -1, "ck_clips_duration"),
    ],
)
def test_clip_check_constraints(insert: Insert, column: str, value: Any, constraint: str) -> None:
    project_id = _project(insert)
    with pytest.raises(IntegrityError, match=constraint):
        _clip(insert, project_id, **{column: value})


def test_clip_defaults_and_project_reference(insert: Insert, migrated: Engine) -> None:
    with pytest.raises(IntegrityError, match="fk_clips_project"):
        _clip(insert, str(uuid.uuid4()))
    clip_id = _clip(insert, _project(insert))
    with migrated.connect() as connection:
        row = connection.execute(
            text("SELECT status, has_audio, probe FROM media.clips WHERE id = :i"), {"i": clip_id}
        ).one()
    assert (row.status, row.has_audio, row.probe) == ("probing", False, {})


def test_deleting_project_removes_timelines_and_clips(insert: Insert, migrated: Engine) -> None:
    project_id = _project(insert)
    _clip(insert, project_id)
    insert(
        "media.timelines", project_id=project_id, created_by=USER,
        version=1, doc="{}", schema_version=1,
    )  # fmt: skip
    with migrated.begin() as connection:
        connection.execute(text("DELETE FROM media.projects WHERE id = :i"), {"i": project_id})
        for table in ("clips", "timelines"):
            count = connection.execute(text(f"SELECT count(*) FROM media.{table}")).scalar_one()
            assert count == 0

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
