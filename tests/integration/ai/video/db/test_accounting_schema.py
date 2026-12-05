# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/video/db/test_accounting_schema.py
# Responsibility:   Implements test_accounting_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tabele workspace_links, privacy_requests, audit_log, usage_outbox oraz schemat app."""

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
Definitions = Callable[[str, str], dict[str, str]]
HASH = b"\x00" * 32


def _link(insert: Insert, **overrides: Any) -> None:
    values: dict[str, Any] = {
        "workspace_id": str(uuid.uuid4()),
        "service": "video",
        "resource_type": "project",
        "resource_id": str(uuid.uuid4()),
        "owner_user_id": USER,
    }
    values.update(overrides)
    insert("media.workspace_links", **values)


def _privacy_request(insert: Insert, **overrides: Any) -> None:
    values: dict[str, Any] = {
        "id": str(uuid.uuid4()),
        "service": "video",
        "kind": "deletion",
        "user_id": USER,
        "status": "received",
    }
    values.update(overrides)
    insert("media.privacy_requests", **values)


def _audit(insert: Insert, **overrides: Any) -> None:
    values: dict[str, Any] = {
        "id": str(uuid.uuid4()),
        "time": "2026-10-06T10:00:00Z",
        "component": "video",
        "action": "project.deleted",
        "outcome": "success",
        "actor_type": "user",
        "prev_hash": HASH,
        "entry_hash": HASH,
    }
    values.update(overrides)
    insert("media.audit_log", **values)


def _usage(insert: Insert, **overrides: Any) -> None:
    values: dict[str, Any] = {
        "idempotency_key": f"audio:{uuid.uuid4()}",
        "reservation_id": str(uuid.uuid4()),
        "user_id": USER,
        "billing_account_id": str(uuid.uuid4()),
        "service": "audio",
        "route": "speech",
        "units": '{"chars": 120}',
    }
    values.update(overrides)
    insert("media.usage_outbox", **values)


@pytest.mark.parametrize(
    ("column", "value", "constraint"),
    [
        ("service", "studio", "ck_links_service"),
        ("resource_type", "clip", "ck_links_resource_type"),
    ],
)
def test_workspace_link_checks(insert: Insert, column: str, value: str, constraint: str) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _link(insert, **{column: value})


def test_workspace_link_key_and_resource_index(
    insert: Insert, index_definitions: Definitions
) -> None:
    workspace, resource = str(uuid.uuid4()), str(uuid.uuid4())
    _link(insert, workspace_id=workspace, resource_id=resource)
    _link(insert, workspace_id=workspace, resource_id=resource, resource_type="render")
    with pytest.raises(IntegrityError, match="workspace_links_pkey"):
        _link(insert, workspace_id=workspace, resource_id=resource)
    definition = index_definitions("media", "workspace_links")["ix_links_resource"]
    assert "(service, resource_type, resource_id)" in definition


def test_privacy_request_checks_and_idempotent_key(insert: Insert, migrated: Engine) -> None:
    request_id = str(uuid.uuid4())
    _privacy_request(insert, id=request_id)
    with pytest.raises(IntegrityError, match="privacy_requests_pkey"):
        _privacy_request(insert, id=request_id, service="audio")
    with pytest.raises(IntegrityError, match="ck_privacy_kind"):
        _privacy_request(insert, kind="rectification")
    with pytest.raises(IntegrityError, match="ck_privacy_service"):
        _privacy_request(insert, service="mail")
    with migrated.connect() as connection:
        row = connection.execute(
            text("SELECT counts, received_at, finished_at FROM media.privacy_requests")
        ).one()
    assert row.counts == {}
    assert row.received_at is not None
    assert row.finished_at is None


def test_privacy_request_has_unique_id_and_service(migrated: Engine) -> None:
    query = text(
        "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
        "WHERE conname = 'uq_privacy_requests_id_service'"
    )
    with migrated.connect() as connection:
        assert connection.execute(query).scalar_one() == "UNIQUE (id, service)"


@pytest.mark.parametrize(
    ("column", "value", "constraint"),
    [
        ("component", "mail", "ck_audit_component"),
        ("outcome", "ok", "ck_audit_outcome"),
        ("actor_type", "robot", "ck_audit_actor_type"),
    ],
)
def test_audit_log_checks(insert: Insert, column: str, value: str, constraint: str) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _audit(insert, **{column: value})


def test_audit_log_indexes_and_two_chains(insert: Insert, index_definitions: Definitions) -> None:
    _audit(insert, component="video", ip_prefix="203.0.113.0/24")
    _audit(insert, component="audio", subject_sub="p:ab12", details='{"k": 1}')
    definitions = index_definitions("media", "audit_log")
    assert '(subject_sub, "time" DESC)' in definitions["ix_audit_subject"]
    assert '(action, "time")' in definitions["ix_audit_action"]
    assert "WHERE (forwarded_at IS NULL)" in definitions["ix_audit_pending"]


def test_audit_log_requires_hashes(insert: Insert) -> None:
    with pytest.raises(IntegrityError, match="prev_hash"):
        _audit(insert, prev_hash=None)
    with pytest.raises(IntegrityError, match="entry_hash"):
        _audit(insert, entry_hash=None)


def test_usage_outbox_checks_and_unique_key(insert: Insert) -> None:
    key = f"audio:{uuid.uuid4()}"
    _usage(insert, idempotency_key=key, route="transcriptions", units='{"audio_s": 30}')
    with pytest.raises(IntegrityError, match="uq_usage_key"):
        _usage(insert, idempotency_key=key)
    with pytest.raises(IntegrityError, match="ck_usage_service"):
        _usage(insert, service="video")
    with pytest.raises(IntegrityError, match="ck_usage_route"):
        _usage(insert, route="music")


def test_usage_outbox_defaults_and_pending_index(
    insert: Insert, migrated: Engine, index_definitions: Definitions
) -> None:
    _usage(insert)
    _usage(insert)
    with migrated.connect() as connection:
        rows = connection.execute(
            text("SELECT id, attempts, reported_at FROM media.usage_outbox ORDER BY id")
        ).all()
    assert [row.id for row in rows] == [rows[0].id, rows[0].id + 1]
    assert all(row.attempts == 0 and row.reported_at is None for row in rows)
    definition = index_definitions("media", "usage_outbox")["ix_usage_pending"]
    assert "(reported_at)" in definition
    assert "WHERE (reported_at IS NULL)" in definition


def test_event_outbox_defaults_and_pending_index(
    insert: Insert, migrated: Engine, index_definitions: Definitions
) -> None:
    event_id = str(uuid.uuid4())
    insert("app.event_outbox", id=event_id, stream="nexus:events:video", envelope='{"type": "x"}')
    with migrated.connect() as connection:
        row = connection.execute(
            text("SELECT attempts, last_error, created_at, published_at FROM app.event_outbox")
        ).one()
    assert row.attempts == 0
    assert (row.last_error, row.published_at) == (None, None)
    assert row.created_at is not None
    definition = index_definitions("app", "event_outbox")["event_outbox_pending"]
    assert "(created_at)" in definition
    assert "WHERE (published_at IS NULL)" in definition
    with pytest.raises(IntegrityError, match="event_outbox_pkey"):
        insert("app.event_outbox", id=event_id, stream="s", envelope="{}")


def test_processed_events_are_idempotent_per_group(insert: Insert) -> None:
    event_id = str(uuid.uuid4())
    insert("app.processed_events", group_name="video.events", event_id=event_id)
    insert("app.processed_events", group_name="audio.events", event_id=event_id)
    with pytest.raises(IntegrityError, match="processed_events_pkey"):
        insert("app.processed_events", group_name="video.events", event_id=event_id)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
