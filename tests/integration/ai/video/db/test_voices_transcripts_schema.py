# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/video/db/test_voices_transcripts_schema.py
# Responsibility:   Implements test_voices_transcripts_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tabele voice_consents, voices, transcripts i transcript_segments."""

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


def _consent(insert: Insert, **overrides: Any) -> str:
    values: dict[str, Any] = {
        "user_id": USER,
        "speaker_name": "Jan Kowalski",
        "speaker_is_user": True,
        "terms_version": "2026-10",
        "statement_accepted": True,
        "sample_cloud_file_id": "f1",
        "user_statement": "Zgoda na klonowanie mojego głosu.",
        "legal_basis": "art6_1a",
    }
    values.update(overrides)
    return str(insert("media.voice_consents", "id", **values))


def _voice(insert: Insert, **overrides: Any) -> None:
    values: dict[str, Any] = {
        "id": f"piper:{uuid.uuid4().hex}",
        "engine": "piper",
        "language": "pl",
        "label": "Gosia",
        "kind": "builtin",
        "model_ref": "pl_PL-gosia-medium",
        "sample_rate": 22050,
        "latency_class": "realtime",
    }
    values.update(overrides)
    insert("media.voices", **values)


def _transcript(insert: Insert, **overrides: Any) -> str:
    values: dict[str, Any] = {
        "user_id": USER,
        "source": "cloud",
        "engine": "faster-whisper",
        "model": "small",
        "status": "done",
        "title": "Nagranie",
    }
    values.update(overrides)
    return str(insert("media.transcripts", "id", **values))


def _segment(insert: Insert, transcript_id: str, **overrides: Any) -> None:
    values: dict[str, Any] = {
        "transcript_id": transcript_id,
        "idx": 0,
        "start_ms": 0,
        "end_ms": 1000,
        "text": "Dzień dobry",
    }
    values.update(overrides)
    insert("media.transcript_segments", **values)


def test_consent_indexes_and_basis(
    insert: Insert, index_definitions: Callable[[str, str], dict[str, str]]
) -> None:
    assert "(user_id)" in index_definitions("media", "voice_consents")["ix_consents_user"]
    _consent(insert, legal_basis="art9_2a")
    with pytest.raises(IntegrityError, match="ck_consents_legal_basis"):
        _consent(insert, legal_basis="art6_1b")


def test_consent_defaults(insert: Insert, migrated: Engine) -> None:
    consent_id = _consent(insert)
    with migrated.connect() as connection:
        row = connection.execute(
            text(
                "SELECT granted_at, revoked_at, samples_purged_at, retention_until "
                "FROM media.voice_consents WHERE id = :i"
            ),
            {"i": consent_id},
        ).one()
    assert row.granted_at is not None
    assert (row.revoked_at, row.samples_purged_at, row.retention_until) == (None, None, None)


def test_builtin_voice_has_no_owner_and_clone_requires_one(insert: Insert) -> None:
    _voice(insert)
    _voice(insert, kind="clone", owner_user_id=USER, latency_class="job")
    with pytest.raises(IntegrityError, match="ck_voices_owner"):
        _voice(insert, owner_user_id=USER)
    with pytest.raises(IntegrityError, match="ck_voices_owner"):
        _voice(insert, kind="clone")


@pytest.mark.parametrize(
    ("column", "value", "constraint"),
    [
        ("kind", "shared", "ck_voices_kind"),
        ("latency_class", "batch", "ck_voices_latency_class"),
        ("sample_rate", 0, "ck_voices_sample_rate"),
    ],
)
def test_voice_check_constraints(insert: Insert, column: str, value: Any, constraint: str) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _voice(insert, **{column: value})


def test_voice_consent_reference_and_default_activity(insert: Insert, migrated: Engine) -> None:
    with pytest.raises(IntegrityError, match="fk_voices_consent"):
        _voice(insert, consent_id=str(uuid.uuid4()))
    voice = f"chatterbox:clone:{uuid.uuid4()}"
    _voice(insert, id=voice, kind="clone", owner_user_id=USER, consent_id=_consent(insert))
    with migrated.connect() as connection:
        active = connection.execute(
            text("SELECT active FROM media.voices WHERE id = :i"), {"i": voice}
        ).scalar_one()
    assert active is True


def test_consent_in_use_cannot_be_deleted(insert: Insert, migrated: Engine) -> None:
    consent_id = _consent(insert)
    _voice(insert, kind="clone", owner_user_id=USER, consent_id=consent_id)
    with pytest.raises(IntegrityError, match="fk_voices_consent"), migrated.begin() as connection:
        connection.execute(
            text("DELETE FROM media.voice_consents WHERE id = :i"), {"i": consent_id}
        )


def test_transcript_index_and_checks(
    insert: Insert, index_definitions: Callable[[str, str], dict[str, str]]
) -> None:
    assert (
        "(user_id, created_at DESC)"
        in index_definitions("media", "transcripts")["ix_transcripts_user_created"]
    )
    for source in ("cloud", "render", "sync"):
        _transcript(insert, source=source)
    with pytest.raises(IntegrityError, match="ck_transcripts_source"):
        _transcript(insert, source="upload")
    with pytest.raises(IntegrityError, match="ck_transcripts_engine"):
        _transcript(insert, engine="vosk")
    with pytest.raises(IntegrityError, match="ck_transcripts_duration"):
        _transcript(insert, duration_ms=-1)


def test_transcript_defaults(insert: Insert, migrated: Engine) -> None:
    transcript_id = _transcript(insert)
    with migrated.connect() as connection:
        row = connection.execute(
            text("SELECT diarized, outputs, deleted_at FROM media.transcripts WHERE id = :i"),
            {"i": transcript_id},
        ).one()
    assert (row.diarized, row.outputs, row.deleted_at) == (False, [], None)


def test_transcript_render_is_detached_when_render_is_deleted(
    insert: Insert, migrated: Engine
) -> None:
    with pytest.raises(IntegrityError, match="fk_transcripts_render"):
        _transcript(insert, render_id=str(uuid.uuid4()))
    render_id = insert(
        "media.renders",
        "id",
        user_id=USER,
        billing_account_id=str(uuid.uuid4()),
        kind="render",
        job_type="media.render",
        service="video",
        preset="mp4",
    )
    transcript_id = _transcript(insert, render_id=str(render_id))
    with migrated.begin() as connection:
        connection.execute(text("DELETE FROM media.renders WHERE id = :i"), {"i": render_id})
        remaining = connection.execute(
            text("SELECT render_id FROM media.transcripts WHERE id = :i"), {"i": transcript_id}
        ).scalar_one()
    assert remaining is None


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"start_ms": 2000, "end_ms": 1000}, "ck_segments_range"),
        ({"start_ms": -5, "end_ms": 10}, "ck_segments_start"),
    ],
)
def test_segment_check_constraints(
    insert: Insert, overrides: dict[str, Any], constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _segment(insert, _transcript(insert), **overrides)


def test_segments_belong_to_transcript_and_follow_its_deletion(
    insert: Insert, migrated: Engine
) -> None:
    with pytest.raises(IntegrityError, match="fk_segments_transcript"):
        _segment(insert, str(uuid.uuid4()))
    transcript_id = _transcript(insert)
    _segment(insert, transcript_id)
    _segment(insert, transcript_id, idx=1, start_ms=1000, end_ms=1000)
    with pytest.raises(IntegrityError, match="transcript_segments_pkey"):
        _segment(insert, transcript_id)
    with migrated.begin() as connection:
        connection.execute(
            text("DELETE FROM media.transcripts WHERE id = :i"), {"i": transcript_id}
        )
        count = connection.execute(text("SELECT count(*) FROM media.transcript_segments"))
        assert count.scalar_one() == 0

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
