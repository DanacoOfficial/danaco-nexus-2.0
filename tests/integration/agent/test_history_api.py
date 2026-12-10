# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_history_api.py
# Responsibility:   Implements test_history_api.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Historia `GET /api/agent/v1/conversations/{id}/messages`: strony, kursor i dostęp."""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from nexus_agent.account_services import default_account_services
from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Message, Run, ToolCall

from support.api_app import OWNER_HEADER, build_app


async def _conversation_with_history(database: Database, owner: uuid.UUID) -> uuid.UUID:
    await database.create_schema()
    conversation = Conversation(owner_id=owner)
    async with database.session() as session:
        session.add(conversation)
        await session.flush()
        for number in range(5):
            session.add(
                Message(
                    conversation_id=conversation.id,
                    role="user",
                    kind="user",
                    content=[{"type": "text", "text": f"pytanie {number}\n[Załączone pliki]"}],
                    meta={"text": f"pytanie {number}", "file_ids": []},
                )
            )
            session.add(
                Message(
                    conversation_id=conversation.id,
                    role="user",
                    kind="tool_results",
                    content=[{"type": "tool_result", "content": "wynik"}],
                    meta={},
                )
            )
            session.add(
                Message(
                    conversation_id=conversation.id,
                    role="assistant",
                    kind="assistant",
                    content=[{"type": "text", "text": f"odpowiedź {number}"}],
                    meta={},
                )
            )
    await database.engine.dispose()
    return conversation.id


def test_history_pages_from_newest_without_tool_results(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data")
    database = Database(f"sqlite+aiosqlite:///{(tmp_path / 'history.db').as_posix()}")
    owner = uuid.uuid4()
    conversation_id = asyncio.run(_conversation_with_history(database, owner))
    client = TestClient(build_app(settings, database, default_account_services(settings)))
    path = f"/api/agent/v1/conversations/{conversation_id}/messages"
    headers = {OWNER_HEADER: str(owner)}

    newest = client.get(path, params={"limit": 4}, headers=headers).json()
    texts = [item["text"] for item in newest["items"]]
    assert texts == ["pytanie 3", "odpowiedź 3", "pytanie 4", "odpowiedź 4"]
    assert newest["next_before_id"] is not None

    older = client.get(
        path, params={"limit": 4, "before_id": newest["next_before_id"]}, headers=headers
    ).json()
    assert [item["text"] for item in older["items"]][-1] == "odpowiedź 2"

    everything = client.get(path, params={"limit": 200}, headers=headers).json()
    assert len(everything["items"]) == 10 and everything["next_before_id"] is None
    assert {item["role"] for item in everything["items"]} == {"user", "assistant"}

    stranger = {OWNER_HEADER: str(uuid.uuid4())}
    assert client.get(path, headers=stranger).status_code == 404
    assert client.get(path, params={"limit": 0}, headers=headers).status_code == 422


async def _run_with_tools(database: Database, owner: uuid.UUID) -> uuid.UUID:
    await database.create_schema()
    conversation = Conversation(owner_id=owner)
    async with database.session() as session:
        session.add(conversation)
        await session.flush()
        run = Run(conversation_id=conversation.id, status="done")
        session.add(run)
        await session.flush()
        for role, kind, text in (
            ("user", "user", "Znajdź hotel"),
            ("assistant", "assistant", "Szukam ofert."),
            ("assistant", "assistant", "Znalazłem trzy hotele."),
        ):
            session.add(
                Message(
                    conversation_id=conversation.id,
                    run_id=run.id,
                    role=role,
                    kind=kind,
                    content=[{"type": "text", "text": text}],
                    meta={"text": text} if role == "user" else {},
                )
            )
        for number, name in enumerate(("web_search", "read_page")):
            session.add(
                ToolCall(
                    run_id=run.id,
                    tool_use_id=f"t{number}",
                    name=name,
                    status="ok",
                    summary=f"wynik {number}",
                    duration_ms=120,
                )
            )
    await database.engine.dispose()
    return conversation.id


def test_history_attaches_run_tools_to_last_answer_of_run(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data")
    database = Database(f"sqlite+aiosqlite:///{(tmp_path / 'tools.db').as_posix()}")
    owner = uuid.uuid4()
    conversation_id = asyncio.run(_run_with_tools(database, owner))
    client = TestClient(build_app(settings, database, default_account_services(settings)))
    path = f"/api/agent/v1/conversations/{conversation_id}/messages"

    items = client.get(path, headers={OWNER_HEADER: str(owner)}).json()["items"]
    assert [len(item["tools"]) for item in items] == [0, 0, 2]
    assert [tool["name"] for tool in items[2]["tools"]] == ["web_search", "read_page"]
    assert items[2]["tools"][0] == {
        "tool_use_id": "t0",
        "name": "web_search",
        "status": "ok",
        "summary": "wynik 0",
        "duration_ms": 120,
    }


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
