# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/engine/test_incognito.py
# Responsibility:   Implements test_incognito.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Rozmowy incognito: wybór bezczynnych, kasowanie plików, zapisu sesji i wpisów bazy wiedzy."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select

from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Run, StoredFile, utcnow
from nexus_agent.engine import incognito
from nexus_agent.storage import FileStorage


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    db = Database(f"sqlite+aiosqlite:///{(tmp_path / 'incognito.db').as_posix()}")
    await db.create_schema()
    yield db
    await db.engine.dispose()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data", incognito_idle_min=30)


OLD = timedelta(hours=2)


async def _conversation(
    database: Database,
    *,
    incognito_: bool = True,
    age: timedelta = OLD,
    session_id: str | None = None,
) -> Conversation:
    conversation = Conversation(
        owner_id=uuid.uuid4(),
        incognito=incognito_,
        updated_at=utcnow() - age,
        claude_session_id=session_id,
    )
    async with database.session() as session:
        session.add(conversation)
    return conversation


async def _file(
    database: Database,
    settings: Settings,
    conversation: Conversation | None,
    indexed: bool = False,
) -> StoredFile:
    storage = FileStorage(settings.files_dir)
    record = StoredFile(
        conversation_id=conversation.id if conversation else None,
        owner_id=uuid.uuid4(),
        origin="upload",
        name="notatka.txt",
        mime="text/plain",
        size=4,
        sha256="0" * 64,
        storage_path=f"aa/{uuid.uuid4().hex}.txt",
        indexed=indexed,
    )
    path = storage.path_of(record)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("dane", encoding="utf-8")
    async with database.session() as session:
        session.add(record)
    return record


def test_knowledge_rules_and_title() -> None:
    assert incognito.write_to_knowledge("knowledge_save", None) is True
    assert incognito.write_to_knowledge("knowledge_notes", {"action": "add"}) is True
    assert incognito.write_to_knowledge("knowledge_notes", {"action": "list"}) is False
    assert incognito.write_to_knowledge("web_search", {}) is False
    assert (
        incognito.title(Conversation(incognito=True, title="Sekretny plan"))
        == "Rozmowa incognito"
    )
    assert incognito.title(Conversation(incognito=False, title="Plan")) == "Plan"


async def test_idle_selects_only_quiet_incognito_conversations(
    database: Database, settings: Settings
) -> None:
    quiet = await _conversation(database)
    fresh = await _conversation(database, age=timedelta(minutes=5))
    regular = await _conversation(database, incognito_=False)
    working = await _conversation(database)
    finished_now = await _conversation(database)
    finished_long_ago = await _conversation(database)
    async with database.session() as session:
        session.add(Run(conversation_id=working.id, status="running"))
        session.add(
            Run(
                conversation_id=finished_now.id,
                status="done",
                finished_at=utcnow() - timedelta(minutes=2),
            )
        )
        session.add(
            Run(
                conversation_id=finished_long_ago.id,
                status="done",
                finished_at=utcnow() - OLD,
            )
        )
    found = set(await incognito.idle(settings, database))
    assert found == {quiet.id, finished_long_ago.id}
    assert fresh.id not in found and regular.id not in found


async def test_delete_conversation_removes_files_session_and_knowledge(
    database: Database, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    sessions: list[str | None] = []
    forgotten: list[list[uuid.UUID]] = []
    monkeypatch.setattr(
        incognito,
        "delete_cli_session_write",
        lambda _settings, session_id: sessions.append(session_id),
    )
    monkeypatch.setattr(
        incognito,
        "_delete_from_knowledge",
        lambda _settings, files: forgotten.append(files),
    )
    conversation = await _conversation(database, session_id="sesja-1")
    plain = await _file(database, settings, conversation)
    indexed = await _file(database, settings, conversation, indexed=True)
    storage = FileStorage(settings.files_dir)

    assert (
        await incognito.delete_conversation(settings, database, conversation.id) is True
    )
    assert not storage.path_of(plain).exists() and not storage.path_of(indexed).exists()
    assert sessions == ["sesja-1"] and forgotten == [[indexed.id]]
    async with database.session() as session:
        assert await session.get(Conversation, conversation.id) is None
        assert (await session.scalars(select(StoredFile))).all() == []
    assert (
        await incognito.delete_conversation(settings, database, conversation.id)
        is False
    )


async def test_delete_conversation_keeps_active_or_regular_conversations(
    database: Database, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(incognito, "delete_cli_session_write", lambda *_args: None)
    active = await _conversation(database, age=timedelta(minutes=1))
    kept = await _file(database, settings, active)
    regular = await _conversation(database, incognito_=False)
    assert await incognito.delete_conversation(settings, database, active.id) is False
    assert await incognito.delete_conversation(settings, database, regular.id) is False
    assert FileStorage(settings.files_dir).path_of(kept).exists()
    async with database.session() as session:
        assert await session.get(StoredFile, kept.id) is not None


async def test_cleanup_idle_counts_and_survives_errors(
    database: Database, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    first, second = await _conversation(database), await _conversation(database)
    calls: list[uuid.UUID] = []

    async def delete(
        _settings: Settings, _database: Database, conversation_id: uuid.UUID
    ) -> bool:
        calls.append(conversation_id)
        if conversation_id == first.id:
            raise RuntimeError("dysk niedostępny")
        return True

    monkeypatch.setattr(incognito, "delete_conversation", delete)
    assert await incognito.cleanup_idle(settings, database) == 1
    assert set(calls) == {first.id, second.id}


async def test_delete_conversation_files_returns_indexed(
    database: Database, settings: Settings
) -> None:
    conversation = await _conversation(database, incognito_=False)
    await _file(database, settings, conversation)
    indexed = await _file(database, settings, conversation, indexed=True)
    other = await _file(database, settings, None)
    storage = FileStorage(settings.files_dir)
    assert await incognito.delete_conversation_files(
        database, storage, conversation.id
    ) == [indexed.id]
    assert storage.path_of(other).exists()
    async with database.session() as session:
        rows = (
            await session.scalars(
                select(StoredFile).where(incognito.without_incognito())
            )
        ).all()
    assert [row.id for row in rows] == [other.id]


def test_session_write_and_knowledge_deletion(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    removed: list[tuple[Path, str]] = []
    monkeypatch.setattr(
        "nexus_agent.engine.cli_sessions.delete_session_write",
        lambda profile, sid: removed.append((profile, sid)),
    )
    incognito.delete_cli_session_write(settings, None)
    incognito.delete_cli_session_write(settings, "abc")
    assert removed == [(settings.claude_profile_dir, "abc")]

    deleted: list[uuid.UUID] = []

    class Base:
        def __init__(self, *_args: Any) -> None:
            pass

        def delete(self, file_id: uuid.UUID) -> None:
            deleted.append(file_id)

    monkeypatch.setattr("nexus_agent.knowledge.KnowledgeBase", Base)
    ids = [uuid.uuid4()]
    incognito._delete_from_knowledge(settings, ids)
    assert deleted == ids

    class Broken(Base):
        def delete(self, file_id: uuid.UUID) -> None:
            raise RuntimeError("Qdrant")

    monkeypatch.setattr("nexus_agent.knowledge.KnowledgeBase", Broken)
    incognito._delete_from_knowledge(settings, ids)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
