# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/video/db/test_video_row_level_security.py
# Responsibility:   Implements test_video_row_level_security.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polityki RLS: rola aplikacji widzi wyłącznie wiersze konta z `app.sub`."""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import DBAPIError

APP_ROLE = "video_test_app"
ALICE, BOB = str(uuid.uuid4()), str(uuid.uuid4())
Insert = Callable[..., Any]
HASH = b"\x00" * 32
PROTECTED_TABLES = (
    "projects", "timelines", "clips", "renders", "render_tasks", "voices", "voice_consents",
    "transcripts", "transcript_segments", "workspace_links", "privacy_requests", "audit_log",
    "usage_outbox",
)  # fmt: skip


@pytest.fixture
def app_role(migrated: Engine) -> str:
    with migrated.begin() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": APP_ROLE}
        ).scalar()
        if not exists:
            connection.execute(text(f"CREATE ROLE {APP_ROLE} NOLOGIN"))
        connection.execute(text(f"GRANT USAGE ON SCHEMA media TO {APP_ROLE}"))
        connection.execute(text(f"GRANT ALL ON ALL TABLES IN SCHEMA media TO {APP_ROLE}"))
    return APP_ROLE


@contextmanager
def _as_app(engine: Engine, role: str, sub: str | None) -> Iterator[Connection]:
    with engine.connect() as connection:
        transaction = connection.begin()
        connection.execute(text(f"SET LOCAL ROLE {role}"))
        if sub is not None:
            connection.execute(text("SELECT set_config('app.sub', :s, true)"), {"s": sub})
        try:
            yield connection
        finally:
            transaction.rollback()


def _count(connection: Connection, table: str) -> int:
    return int(connection.execute(text(f"SELECT count(*) FROM media.{table}")).scalar_one())


def _seed_account(insert: Insert, user: str) -> None:
    project = insert(
        "media.projects", "id", user_id=user, kind="video", title="Spot", aspect="16:9",
        width=1920, height=1080, fps=30, cloud_folder=f"Nexus/Video/{uuid.uuid4().hex}/",
    )  # fmt: skip
    insert(
        "media.timelines", project_id=project, version=1, doc=json.dumps({}), schema_version=1,
        created_by=user,
    )  # fmt: skip
    insert("media.clips", project_id=project, user_id=user, source="cloud", media_kind="video")
    render = insert(
        "media.renders", "id", user_id=user, billing_account_id=str(uuid.uuid4()), kind="render",
        job_type="media.render", service="video", preset="mp4-h264",
    )  # fmt: skip
    insert(
        "media.render_tasks", render_id=render, seq=1, task_id=str(uuid.uuid4()),
        agent_kind="program", program="ffmpeg",
    )  # fmt: skip
    consent = insert(
        "media.voice_consents", "id", user_id=user, speaker_name="Jan", speaker_is_user=True,
        terms_version="2026-10", statement_accepted=True, sample_cloud_file_id="f1",
        user_statement="Zgoda.", legal_basis="art6_1a",
    )  # fmt: skip
    insert(
        "media.voices", id=f"clone:{uuid.uuid4()}", engine="chatterbox", language="pl",
        label="Klon", kind="clone", owner_user_id=user, consent_id=consent, model_ref="m",
        sample_rate=24000, latency_class="job",
    )  # fmt: skip
    transcript = insert(
        "media.transcripts", "id", user_id=user, source="cloud", engine="faster-whisper",
        model="small", status="done", title="Nagranie",
    )  # fmt: skip
    insert(
        "media.transcript_segments", transcript_id=transcript, idx=0, start_ms=0, end_ms=10,
        text="Dzień dobry",
    )  # fmt: skip
    insert(
        "media.workspace_links", workspace_id=str(uuid.uuid4()), service="video",
        resource_type="project", resource_id=project, owner_user_id=user,
    )  # fmt: skip
    insert(
        "media.privacy_requests", id=str(uuid.uuid4()), service="video", kind="export",
        user_id=user, status="received",
    )  # fmt: skip
    insert(
        "media.audit_log", id=str(uuid.uuid4()), time="2026-10-06T10:00:00Z", component="video",
        action="project.deleted", outcome="success", actor_type="user", subject_sub=user,
        prev_hash=HASH, entry_hash=HASH,
    )  # fmt: skip
    insert(
        "media.usage_outbox", idempotency_key=f"audio:{uuid.uuid4()}",
        reservation_id=str(uuid.uuid4()), user_id=user, billing_account_id=str(uuid.uuid4()),
        service="audio", route="speech", units='{"chars": 1}',
    )  # fmt: skip


def _seed_builtin_voice(insert: Insert) -> None:
    insert(
        "media.voices", id="piper:pl_PL-gosia-medium", engine="piper", language="pl",
        label="Gosia", kind="builtin", model_ref="pl_PL-gosia-medium", sample_rate=22050,
        latency_class="realtime",
    )  # fmt: skip


@pytest.fixture
def seeded(insert: Insert) -> None:
    _seed_account(insert, ALICE)
    _seed_account(insert, BOB)
    _seed_builtin_voice(insert)


def test_every_media_table_has_row_level_security_enabled(migrated: Engine) -> None:
    query = text(
        "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
        "WHERE n.nspname = 'media' AND c.relkind = 'r' AND c.relrowsecurity"
    )
    with migrated.connect() as connection:
        enabled = {row[0] for row in connection.execute(query)}
    assert enabled == set(PROTECTED_TABLES)


@pytest.mark.usefixtures("seeded")
def test_query_without_account_returns_nothing(migrated: Engine, app_role: str) -> None:
    with _as_app(migrated, app_role, None) as connection:
        assert {table: _count(connection, table) for table in PROTECTED_TABLES} == {
            table: 1 if table == "voices" else 0 for table in PROTECTED_TABLES
        }


@pytest.mark.usefixtures("seeded")
@pytest.mark.parametrize("table", PROTECTED_TABLES)
def test_account_sees_only_own_rows(migrated: Engine, app_role: str, table: str) -> None:
    expected = 2 if table == "voices" else 1
    for sub in (ALICE, BOB):
        with _as_app(migrated, app_role, sub) as connection:
            assert _count(connection, table) == expected


@pytest.mark.usefixtures("seeded")
def test_account_cannot_write_rows_of_another_account(migrated: Engine, app_role: str) -> None:
    with (
        _as_app(migrated, app_role, ALICE) as connection,
        pytest.raises(DBAPIError, match="row-level security"),
    ):
        connection.execute(
            text(
                "INSERT INTO media.privacy_requests (id, service, kind, user_id, status) "
                "VALUES (:i, 'video', 'export', :u, 'received')"
            ),
            {"i": str(uuid.uuid4()), "u": BOB},
        )


@pytest.mark.usefixtures("seeded")
def test_account_cannot_modify_foreign_or_builtin_rows(migrated: Engine, app_role: str) -> None:
    with _as_app(migrated, app_role, ALICE) as connection:
        updated = connection.execute(text("UPDATE media.projects SET title = 'x'")).rowcount
        voices = connection.execute(text("UPDATE media.voices SET label = 'x'")).rowcount
        assert (updated, voices) == (1, 1)


@pytest.mark.usefixtures("seeded")
def test_audit_log_accepts_system_entries_without_subject(migrated: Engine, app_role: str) -> None:
    with _as_app(migrated, app_role, ALICE) as connection:
        connection.execute(
            text(
                "INSERT INTO media.audit_log (id, time, component, action, outcome, actor_type, "
                "prev_hash, entry_hash) VALUES (:i, now(), 'video', 'render.deleted', 'denied', "
                "'system', :h, :h)"
            ),
            {"i": str(uuid.uuid4()), "h": HASH},
        )
        assert _count(connection, "audit_log") == 1


@pytest.mark.usefixtures("seeded")
def test_empty_account_setting_returns_nothing(migrated: Engine, app_role: str) -> None:
    with _as_app(migrated, app_role, "") as connection:
        assert _count(connection, "projects") == 0

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
