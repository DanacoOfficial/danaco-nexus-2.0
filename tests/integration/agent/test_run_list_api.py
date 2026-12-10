# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_run_list_api.py
# Responsibility:   Implements test_run_list_api.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Lista przebiegów `GET /runs`, stan `GET /runs/{id}` w polach kontraktu i rejestr `GET /modes`."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from nexus_agent.account_services import default_account_services
from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Run

from support.api_app import OWNER_HEADER, build_app

API = "/api/agent/v1"
START = datetime(2026, 12, 1, 8, 0, tzinfo=UTC)


async def _runs(database: Database, owner: uuid.UUID) -> tuple[uuid.UUID, list[uuid.UUID]]:
    await database.create_schema()
    visible = Conversation(owner_id=owner, title="Raport", meta={"source_app": "ai"})
    hidden = Conversation(owner_id=owner, title="Prywatna", incognito=True)
    foreign = Conversation(owner_id=uuid.uuid4(), title="Cudza")
    ids: list[uuid.UUID] = []
    async with database.session() as session:
        session.add_all([visible, hidden, foreign])
        await session.flush()
        for number in range(5):
            run = Run(
                conversation_id=visible.id,
                status="done" if number % 2 == 0 else "failed",
                created_at=START + timedelta(minutes=number),
                started_at=START + timedelta(minutes=number, seconds=3),
                usage={"input_tokens": 10, "credits_charged": 4},
            )
            session.add(run)
            await session.flush()
            ids.append(run.id)
        session.add(Run(conversation_id=hidden.id, status="done", created_at=START))
        session.add(Run(conversation_id=foreign.id, status="done", created_at=START))
    await database.engine.dispose()
    return visible.id, ids


def _client(tmp_path: Path) -> tuple[TestClient, uuid.UUID, list[uuid.UUID], dict[str, str]]:
    settings = Settings(data_dir=tmp_path / "data")
    database = Database(f"sqlite+aiosqlite:///{(tmp_path / 'runs.db').as_posix()}")
    owner = uuid.uuid4()
    conversation_id, ids = asyncio.run(_runs(database, owner))
    client = TestClient(build_app(settings, database, default_account_services(settings)))
    return client, conversation_id, ids, {OWNER_HEADER: str(owner)}


def test_run_list_pages_newest_first_without_incognito_and_foreign(tmp_path: Path) -> None:
    client, conversation_id, ids, headers = _client(tmp_path)

    first = client.get(f"{API}/runs", params={"limit": 3}, headers=headers).json()
    assert [item["id"] for item in first["items"]] == [str(run) for run in ids[::-1][:3]]
    assert first["items"][0]["conversation_title"] == "Raport"
    assert first["items"][0]["source_app"] == "ai"
    assert first["next_cursor"] is not None

    rest = client.get(
        f"{API}/runs", params={"limit": 3, "cursor": first["next_cursor"]}, headers=headers
    ).json()
    assert [item["id"] for item in rest["items"]] == [str(ids[1]), str(ids[0])]
    assert rest["next_cursor"] is None

    failed = client.get(f"{API}/runs", params={"status": "failed"}, headers=headers).json()
    assert {item["status"] for item in failed["items"]} == {"failed"}
    window = {
        "from": (START + timedelta(minutes=1)).isoformat(),
        "to": (START + timedelta(minutes=3)).isoformat(),
    }
    ranged = client.get(f"{API}/runs", params=window, headers=headers).json()
    assert [item["id"] for item in ranged["items"]] == [str(ids[2]), str(ids[1])]
    by_conversation = client.get(
        f"{API}/runs", params={"conversation_id": str(conversation_id)}, headers=headers
    ).json()
    assert len(by_conversation["items"]) == 5

    assert client.get(f"{API}/runs", params={"cursor": "zly"}, headers=headers).status_code == 422
    assert client.get(f"{API}/runs", params={"status": "x"}, headers=headers).status_code == 422
    assert client.get(f"{API}/runs").status_code == 401


def test_run_state_has_contract_fields(tmp_path: Path) -> None:
    client, _conversation_id, ids, headers = _client(tmp_path)
    state = client.get(f"{API}/runs/{ids[0]}", headers=headers).json()
    assert state["status"] == "done"
    assert state["start_s"] == 3.0
    assert state["credits_charged"] == 4
    assert state["credit_limit_per_run"] is None
    assert state["queue_position"] is None
    assert state["usage"]["input_tokens"] == 10


def test_modes_follow_source_app_and_guard_run_start(tmp_path: Path) -> None:
    client, conversation_id, _ids, headers = _client(tmp_path)
    agent = client.get(f"{API}/modes", headers=headers).json()["items"]
    assert [mode["id"] for mode in agent] == ["chat", "research"]
    workspace = client.get(f"{API}/modes", params={"source_app": "workspace"}, headers=headers)
    assert [mode["id"] for mode in workspace.json()["items"]] == ["chat", "code"]
    assert set(agent[0]) == {"id", "name", "description", "owner", "version"}

    body = {
        "conversation_id": str(conversation_id),
        "source_app": "agent",
        "mode": "site",
        "input": {"text": "Zbuduj stronę"},
    }
    assert client.post(f"{API}/runs", json=body, headers=headers).status_code == 422
    allowed = {**body, "source_app": "builder"}
    assert client.post(f"{API}/runs", json=allowed, headers=headers).status_code == 202


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
