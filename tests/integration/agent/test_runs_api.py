# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_runs_api.py
# Responsibility:   Implements test_runs_api.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wysyłka `POST /api/agent/v1/runs`: nowy przebieg, `Idempotency-Key`, dopisek i odmowy."""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from nexus_agent.account_services import default_account_services
from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Message, Run
from sqlalchemy import func, select

from support.api_app import OWNER_HEADER, build_app

RUNS = "/api/agent/v1/runs"


async def _prepare(database: Database, owner: uuid.UUID) -> uuid.UUID:
    await database.create_schema()
    conversation = Conversation(owner_id=owner)
    async with database.session() as session:
        session.add(conversation)
    await database.engine.dispose()
    return conversation.id


async def _count(database: Database, model: type[Message | Run]) -> int:
    async with database.session() as session:
        count = int(await session.scalar(select(func.count()).select_from(model)) or 0)
    await database.engine.dispose()
    return count


def _setup(tmp_path: Path) -> tuple[TestClient, Database, uuid.UUID, dict[str, str]]:
    settings = Settings(data_dir=tmp_path / "data")
    database = Database(f"sqlite+aiosqlite:///{(tmp_path / 'runs.db').as_posix()}")
    owner = uuid.uuid4()
    conversation_id = asyncio.run(_prepare(database, owner))
    client = TestClient(build_app(settings, database, default_account_services(settings)))
    return client, database, conversation_id, {OWNER_HEADER: str(owner)}


def _body(conversation_id: uuid.UUID, text: str) -> dict[str, object]:
    return {
        "conversation_id": str(conversation_id),
        "source_app": "ai",
        "mode": "chat",
        "input": {"text": text, "file_refs": [], "voice": False},
        "context_refs": [{"kind": "memory", "id": "m1"}],
    }


def test_start_run_queues_run_and_repeats_by_idempotency_key(tmp_path: Path) -> None:
    client, database, conversation_id, headers = _setup(tmp_path)
    keyed = {**headers, "Idempotency-Key": "req-1"}

    first = client.post(RUNS, json=_body(conversation_id, "Podsumuj dzień"), headers=keyed)
    assert first.status_code == 202
    data = first.json()
    assert data["conversation_id"] == str(conversation_id)
    assert data["status"] == "queued"
    assert data["appended"] is False and data["replayed"] is False

    again = client.post(RUNS, json=_body(conversation_id, "Podsumuj dzień"), headers=keyed)
    assert again.status_code == 202
    assert again.json()["run_id"] == data["run_id"] and again.json()["replayed"] is True
    assert asyncio.run(_count(database, Run)) == 1
    assert asyncio.run(_count(database, Message)) == 1


def test_second_message_joins_queued_run(tmp_path: Path) -> None:
    client, database, conversation_id, headers = _setup(tmp_path)
    first = client.post(RUNS, json=_body(conversation_id, "Pierwsza"), headers=headers).json()
    second = client.post(RUNS, json=_body(conversation_id, "Druga"), headers=headers).json()
    assert second["appended"] is True and second["run_id"] == first["run_id"]
    assert asyncio.run(_count(database, Run)) == 1
    assert asyncio.run(_count(database, Message)) == 2


def test_message_records_source_mode_and_context(tmp_path: Path) -> None:
    client, database, conversation_id, headers = _setup(tmp_path)
    client.post(RUNS, json=_body(conversation_id, "Treść"), headers=headers)

    async def saved_meta() -> dict[str, object]:
        async with database.session() as session:
            message = await session.scalar(select(Message))
        await database.engine.dispose()
        assert message is not None
        return message.meta

    meta = asyncio.run(saved_meta())
    assert meta["source_app"] == "ai" and meta["mode"] == "chat"
    assert meta["context_refs"] == [{"kind": "memory", "id": "m1"}]


def test_start_run_rejects_foreign_conversation_and_empty_input(tmp_path: Path) -> None:
    client, _database, conversation_id, headers = _setup(tmp_path)
    stranger = {OWNER_HEADER: str(uuid.uuid4())}
    assert client.post(RUNS, json=_body(conversation_id, "x"), headers=stranger).status_code == 404
    assert client.post(RUNS, json=_body(conversation_id, "  "), headers=headers).status_code == 422
    unknown_mode = {**_body(conversation_id, "x"), "mode": "code"}
    assert client.post(RUNS, json=unknown_mode, headers=headers).status_code == 422
    assert client.post(RUNS, json=_body(conversation_id, "x")).status_code == 401


def test_start_run_without_conversation_creates_one_once(tmp_path: Path) -> None:
    client, database, _conversation_id, headers = _setup(tmp_path)
    keyed = {**headers, "Idempotency-Key": "new-1"}
    body = {"incognito": True, "source_app": "ai", "input": {"text": "Nowy temat"}}

    first = client.post(RUNS, json=body, headers=keyed).json()
    again = client.post(RUNS, json=body, headers=keyed).json()
    assert again["conversation_id"] == first["conversation_id"] and again["replayed"] is True

    async def created() -> Conversation | None:
        async with database.session() as session:
            found = await session.get(Conversation, uuid.UUID(first["conversation_id"]))
        await database.engine.dispose()
        return found

    conversation = asyncio.run(created())
    assert conversation is not None and conversation.incognito is True
    assert conversation.meta == {"source_app": "ai", "mode": "chat"}


def test_follow_up_to_known_run_and_conflict_after_finish(tmp_path: Path) -> None:
    client, _database, conversation_id, headers = _setup(tmp_path)
    started = client.post(RUNS, json=_body(conversation_id, "Start"), headers=headers)
    run_id = started.json()["run_id"]
    follow_up = client.post(f"{RUNS}/{run_id}/messages", json={"text": "Dopisek"}, headers=headers)
    assert follow_up.status_code == 202
    assert follow_up.json()["run_id"] == run_id and follow_up.json()["appended"] is True
    cancelled = client.post(f"{RUNS}/{run_id}/cancel", headers=headers)
    assert cancelled.json() == {"status": "cancelled"}
    late = client.post(f"{RUNS}/{run_id}/messages", json={"text": "Za późno"}, headers=headers)
    assert late.status_code == 409
    stranger = {OWNER_HEADER: str(uuid.uuid4())}
    foreign = client.post(f"{RUNS}/{run_id}/messages", json={"text": "x"}, headers=stranger)
    assert foreign.status_code == 404


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
