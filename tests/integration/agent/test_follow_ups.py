# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_follow_ups.py
# Responsibility:   Implements test_follow_ups.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wiadomości dopisane w trakcie pracy agenta (``nexus.dopiski``).

Do 27 września 2026 każda wiadomość do rozmowy z trwającym zadaniem dostawała 409, a jedyną
drogą, żeby coś agentowi powiedzieć, było zatrzymanie pracy. Teraz wiadomość idzie na wejście
CLI i agent dostaje ją po bieżącym kroku; nieodebrana przechodzi do następnego zadania.
Atrapa CLI (``tests/fake_claude.py``, scenariusz ``follow_up``) czeka w połowie tury na dopisek
i wplata go w pracę tak jak prawdziwe CLI 2.1.270.
"""

from __future__ import annotations

import asyncio
import sys
import uuid
from pathlib import Path

import pytest
from nexus_agent.db import Database, Message, Run
from nexus_agent.engine import follow_ups
from nexus_agent.engine.runner import AgentRunner
from nexus_agent_api.messages import _attach_to_ongoing
from nexus_agent_api.turns import build_turns
from sqlalchemy import select, update

from support.run_setup import add_run, events, prepare

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="grupy procesów i skrypty wykonywalne POSIX"
)


def body(text: str) -> tuple[list[dict], dict]:
    return [{"type": "text", "text": text}], {"text": text, "file_ids": [], "voice": False}


async def messages(database: Database, conversation_id: uuid.UUID) -> list[Message]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(
                    select(Message)
                    .where(Message.conversation_id == conversation_id)
                    .order_by(Message.id)
                )
            ).all()
        )


async def run_rows(database: Database, conversation_id: uuid.UUID) -> dict[uuid.UUID, Run]:
    async with database.session() as session:
        all_ = (
            await session.scalars(select(Run).where(Run.conversation_id == conversation_id))
        ).all()
    return {run.id: run for run in all_}


async def set_status(database: Database, run_id: uuid.UUID, status: str) -> None:
    async with database.session() as session:
        await session.execute(update(Run).where(Run.id == run_id).values(status=status))


async def test_follow_up_reaches_running_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_CLAUDE_SLEEP", "20")
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "follow_up"
    )
    await set_status(database, run_id, "running")
    task = asyncio.create_task(AgentRunner(settings, database).execute(run_id))
    for _ in range(200):
        if any(event.type == "text.delta" for event in await events(database, run_id)):
            break
        await asyncio.sleep(0.05)

    content, meta = body("Zrób to na niebiesko")
    response = await _attach_to_ongoing(database, conversation_id, content, meta, [])
    assert response is not None and response["run_id"] == str(run_id)
    follow_up_id = response["dopisek"]

    # Atrapa czeka na dopisek do 20 s; odebrany kończy turę po sekundzie, dwóch.
    await asyncio.wait_for(task, 15)
    runs = await run_rows(database, conversation_id)
    assert runs[run_id].status == "done"
    assert len(runs) == 1, "odebrany dopisek nie może otwierać nowego zadania"

    saved = {message.id: message for message in await messages(database, conversation_id)}
    assert follow_ups.state(saved[follow_up_id]) == follow_ups.RECEIVED
    types = [event.type for event in await events(database, run_id)]
    assert "dopisek" in types and "dopisek.odebrany" in types
    assert types.index("dopisek") < types.index("dopisek.odebrany") < types.index("run.completed")
    text = "".join(
        str(event.data.get("text", ""))
        for event in await events(database, run_id)
        if event.type == "text.delta"
    )
    assert "Uwzględniam: Zrób to na niebiesko" in text

    # Historia: jedna tura agenta z dopiskiem w środku, nie rozcięta na dwie.
    turns = build_turns(list(saved.values()), {}, {}, runs)
    agent_turn = [turn for turn in turns if turn["type"] == "assistant"]
    assert len(agent_turn) == 1
    items = agent_turn[0]["items"]
    follow_up = next(element for element in items if element["kind"] == "dopisek")
    assert follow_up == {
        "kind": "dopisek",
        "id": follow_up_id,
        "text": "Zrób to na niebiesko",
        "files": [],
        "stan": follow_ups.RECEIVED,
    }
    assert [turn["type"] for turn in turns] == ["user", "assistant"]


async def test_follow_up_after_result_opens_next_turn_of_same_task(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    await set_status(database, run_id, "running")
    # Dopisek czeka w bazie, zanim CLI skończy pierwszą turę: przy wyniku idzie na wejście
    # i atrapa (jak prawdziwe CLI) zaczyna od niego kolejną turę, zamiast zakończyć pracę.
    content, meta = body("A jeszcze jedno")
    response = await _attach_to_ongoing(database, conversation_id, content, meta, [])
    assert response is not None
    await asyncio.wait_for(AgentRunner(settings, database).execute(run_id), 30)

    runs = await run_rows(database, conversation_id)
    assert runs[run_id].status == "done" and len(runs) == 1
    text = "".join(
        str(event.data.get("text", ""))
        for event in await events(database, run_id)
        if event.type == "text.delta"
    )
    assert "Po wyniku: A jeszcze jedno" in text
    saved = {message.id: message for message in await messages(database, conversation_id)}
    assert follow_ups.state(saved[response["dopisek"]]) == follow_ups.RECEIVED


async def test_unreceived_follow_up_moves_to_new_task(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "crash"
    )
    await set_status(database, run_id, "running")
    content, meta = body("Nie zgub tego")
    response = await _attach_to_ongoing(database, conversation_id, content, meta, [])
    assert response is not None
    await asyncio.wait_for(AgentRunner(settings, database).execute(run_id), 30)

    runs = await run_rows(database, conversation_id)
    assert runs[run_id].status == "failed"
    new = [run for run in runs.values() if run.id != run_id]
    assert len(new) == 1 and new[0].status == "queued"
    saved = await messages(database, conversation_id)
    assert all(message.id != response["dopisek"] for message in saved)
    moved = [message for message in saved if message.run_id == new[0].id]
    assert len(moved) == 1
    assert moved[0].content == content
    assert follow_ups.state(moved[0]) is None
    assert moved[0].meta["dopisek_z"] == str(run_id)
    # Przeniesiona wiadomość jest zwykłą wiadomością nowego zadania, za turą poprzedniego.
    turns = build_turns(saved, {}, {}, runs)
    assert [(turn["type"], turn["run_id"]) for turn in turns][-2:] == [
        ("user", str(new[0].id)),
        ("assistant", str(new[0].id)),
    ]


async def test_stopping_keeps_follow_up(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    await set_status(database, run_id, "running")
    task = asyncio.create_task(AgentRunner(settings, database).execute(run_id))
    for _ in range(200):
        if any(event.type == "text.delta" for event in await events(database, run_id)):
            break
        await asyncio.sleep(0.05)
    content, meta = body("Po zatrzymaniu też odpowiedz")
    assert await _attach_to_ongoing(database, conversation_id, content, meta, []) is not None
    async with database.session() as session:
        await session.execute(update(Run).where(Run.id == run_id).values(cancel_requested=True))
    await asyncio.wait_for(task, 30)

    runs = await run_rows(database, conversation_id)
    assert runs[run_id].status == "cancelled"
    new = [run for run in runs.values() if run.id != run_id]
    assert len(new) == 1 and new[0].status == "queued"


async def test_message_to_stopping_task_opens_next_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    async with database.session() as session:
        await session.execute(
            update(Run).where(Run.id == run_id).values(status="running", cancel_requested=True)
        )
    content, meta = body("Zacznij od nowa")
    response = await _attach_to_ongoing(database, conversation_id, content, meta, [])
    assert response is not None and response["dolaczona"] is True
    assert response["run_id"] != str(run_id)
    runs = await run_rows(database, conversation_id)
    assert runs[uuid.UUID(response["run_id"])].status == "queued"


async def test_free_conversation_is_not_follow_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    await set_status(database, run_id, "done")
    content, meta = body("Nowe zadanie")
    assert await _attach_to_ongoing(database, conversation_id, content, meta, []) is None


async def test_task_with_several_messages_receives_all_of_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    content, meta = body("Druga część polecenia")
    response = await _attach_to_ongoing(database, conversation_id, content, meta, [])
    assert response == {
        "run_id": str(run_id),
        "conversation_id": str(conversation_id),
        "status": "queued",
        "dolaczona": True,
    }
    await asyncio.wait_for(AgentRunner(settings, database).execute(run_id), 30)
    from support.run_setup import calls

    prompt = calls(log)[-1]["prompt"]
    assert "Zamień na PNG" in prompt and "Druga część polecenia" in prompt
    assert prompt.index("Zamień na PNG") < prompt.index("Druga część polecenia")


async def test_second_conversation_runs_beside_busy_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Zajęta rozmowa nie blokuje innej: głos w trakcie pracy rusza właśnie w nowej rozmowie."""
    _settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    await set_status(database, run_id, "running")
    from nexus_agent.db import Conversation

    second = Conversation(id=uuid.uuid4())
    async with database.session() as session:
        session.add(second)
    content, meta = body("Porozmawiajmy")
    assert await _attach_to_ongoing(database, second.id, content, meta, []) is None
    second_run = await add_run(database, second.id, "Porozmawiajmy")
    assert second_run != run_id


async def test_follow_up_state_does_not_regress(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Spóźniony zapis „przekazana” nie cofa „odebrana” — inaczej odebrany dopisek wróciłby
    w następnym zadaniu. Wyścig wyszedł, gdy atrapa CLI oddała echo szybciej niż zapis w bazie."""
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    await set_status(database, run_id, "running")
    content, meta = body("Szybkie echo")
    response = await _attach_to_ongoing(database, conversation_id, content, meta, [])
    assert response is not None
    runner = AgentRunner(settings, database)
    await runner._set_follow_up_state(response["dopisek"], follow_ups.RECEIVED)
    await runner._set_follow_up_state(response["dopisek"], follow_ups.PASSED)
    saved = {message.id: message for message in await messages(database, conversation_id)}
    assert follow_ups.state(saved[response["dopisek"]]) == follow_ups.RECEIVED
    assert follow_ups.forward(follow_ups.EXPECTS, follow_ups.PASSED)
    assert not follow_ups.forward(follow_ups.RECEIVED, follow_ups.PASSED)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
