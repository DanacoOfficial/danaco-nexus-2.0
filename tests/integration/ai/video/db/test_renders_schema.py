# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/video/db/test_renders_schema.py
# Responsibility:   Implements test_renders_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tabele renders i render_tasks: indeksy, ograniczenia CHECK, klucze obce i kaskady."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

USER = str(uuid.uuid4())
Insert = Callable[..., Any]


def _render(insert: Insert, **overrides: Any) -> str:
    values: dict[str, Any] = {
        "user_id": USER, "billing_account_id": str(uuid.uuid4()), "kind": "render",
        "job_type": "media.render", "service": "video", "preset": "mp4-h264",
    }  # fmt: skip
    values.update(overrides)
    return str(insert("media.renders", "id", **values))


def _task(insert: Insert, render_id: str, **overrides: Any) -> None:
    values: dict[str, Any] = {
        "render_id": render_id, "seq": 1, "task_id": str(uuid.uuid4()), "agent_kind": "program",
        "program": "ffmpeg",
    }  # fmt: skip
    values.update(overrides)
    insert("media.render_tasks", **values)


def test_render_indexes(index_definitions: Callable[[str, str], dict[str, str]]) -> None:
    indexes = index_definitions("media", "renders")
    assert "(user_id, status)" in indexes["ix_renders_user_status"]
    assert "(project_id, queued_at DESC)" in indexes["ix_renders_project"]


@pytest.mark.parametrize("status", ["starting", "running", "succeeded", "failed", "cancelled"])
def test_render_accepts_every_status(insert: Insert, status: str) -> None:
    _render(insert, status=status)


@pytest.mark.parametrize(
    ("column", "value", "constraint"),
    [
        ("status", "queued", "ck_renders_status"),
        ("kind", "export", "ck_renders_kind"),
        ("job_type", "media.unknown", "ck_renders_job_type"),
        ("service", "audio", "ck_renders_service"),
        ("credits_estimated", -1, "ck_renders_credits"),
        ("credits_charged", -1, "ck_renders_credits"),
    ],
)
def test_render_check_constraints(insert: Insert, column: str, value: Any, constraint: str) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _render(insert, **{column: value})


def test_render_defaults(insert: Insert, migrated: Engine) -> None:
    render_id = _render(insert)
    with migrated.connect() as connection:
        row = connection.execute(
            text(
                "SELECT status, params, outputs, metrics, credits_estimated, credits_charged, "
                "queued_at, deleted_at FROM media.renders WHERE id = :i"
            ),
            {"i": render_id},
        ).one()
    assert (row.status, row.params, row.outputs, row.metrics) == ("starting", {}, [], {})
    assert (row.credits_estimated, row.credits_charged) == (0, 0)
    assert row.queued_at is not None and row.deleted_at is None


def test_render_project_is_detached_when_project_is_deleted(
    insert: Insert, migrated: Engine
) -> None:
    with pytest.raises(IntegrityError, match="fk_renders_project"):
        _render(insert, project_id=str(uuid.uuid4()))
    project_id = insert(
        "media.projects", "id", user_id=USER, kind="video", title="Spot", aspect="16:9",
        width=1920, height=1080, fps=30, cloud_folder="Nexus/Video/spot/",
    )  # fmt: skip
    render_id = _render(insert, project_id=str(project_id))
    with migrated.begin() as connection:
        connection.execute(text("DELETE FROM media.projects WHERE id = :i"), {"i": project_id})
        remaining = connection.execute(
            text("SELECT project_id FROM media.renders WHERE id = :i"), {"i": render_id}
        ).scalar_one()
    assert remaining is None


def test_render_task_indexes(index_definitions: Callable[[str, str], dict[str, str]]) -> None:
    indexes = index_definitions("media", "render_tasks")
    unique = indexes["uq_render_tasks_task"]
    assert "UNIQUE" in unique and "(task_id)" in unique
    open_tasks = indexes["ix_render_tasks_open"]
    assert "(status)" in open_tasks and "starting" in open_tasks


def test_render_task_requires_render(insert: Insert) -> None:
    with pytest.raises(IntegrityError, match="fk_render_tasks_render"):
        _task(insert, str(uuid.uuid4()))


def test_render_task_agent_task_is_unique(insert: Insert) -> None:
    render_id = _render(insert)
    task_id = str(uuid.uuid4())
    _task(insert, render_id, task_id=task_id)
    with pytest.raises(IntegrityError, match="uq_render_tasks_task"):
        _task(insert, render_id, seq=2, task_id=task_id)
    with pytest.raises(IntegrityError, match="render_tasks_pkey"):
        _task(insert, render_id, seq=1)


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"agent_kind": "workflow"}, "ck_render_tasks_agent_kind"),
        ({"status": "queued"}, "ck_render_tasks_status"),
        ({"program": None}, "ck_render_tasks_target"),
        ({"agent_kind": "tool", "program": None}, "ck_render_tasks_target"),
        ({"credits_charged": -1}, "ck_render_tasks_credits"),
    ],
)
def test_render_task_check_constraints(
    insert: Insert, overrides: dict[str, Any], constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _task(insert, _render(insert), **overrides)


def test_tool_task_with_tool_name_is_accepted(insert: Insert) -> None:
    _task(insert, _render(insert), agent_kind="tool", program=None, tool="transcribe_audio")


def test_deleting_render_removes_tasks(insert: Insert, migrated: Engine) -> None:
    render_id = _render(insert)
    _task(insert, render_id)
    with migrated.begin() as connection:
        connection.execute(text("DELETE FROM media.renders WHERE id = :i"), {"i": render_id})
        assert connection.execute(text("SELECT count(*) FROM media.render_tasks")).scalar_one() == 0

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
