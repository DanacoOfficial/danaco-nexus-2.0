# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/engine/test_command_responses.py
# Responsibility:   Implements test_command_responses.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Odpowiedzi Nexusa na polecenia „/” liczone lokalnie: pomoc, tytuł, kontekst, zużycie, stan."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Iterable
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from nexus_agent.db import Conversation, Database, Message, Run, ToolCall, utcnow
from nexus_agent.engine.command_catalog import NOT_IN_SERVICE
from nexus_agent.engine.command_responses import local_response
from nexus_agent.engine.commands import Decision, command, recognize


class Credits:
    """Klasa liczy koszt przebiegu jako liczbę wywołanych narzędzi plus jeden."""

    def run_cost(self, usage: dict[str, Any] | None, tools: Iterable[str] = ()) -> int:
        return 1 + len(list(tools))


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    db = Database(f"sqlite+aiosqlite:///{(tmp_path / 'commands.db').as_posix()}")
    await db.create_schema()
    yield db
    await db.engine.dispose()


async def _conversation(
    database: Database, owner: uuid.UUID, **values: Any
) -> Conversation:
    conversation = Conversation(owner_id=owner, **values)
    async with database.session() as session:
        session.add(conversation)
    return conversation


def _decision(name: str, arguments: str = "") -> Decision:
    pol = command(name)
    assert pol is not None
    return Decision(
        to_cli=None, command=pol, name=name, arguments=arguments, local=True
    )


async def _answer(
    database: Database,
    name: str,
    conversation: Conversation,
    arguments: str = "",
    **extra: Any,
) -> str:
    return await local_response(
        database,
        _decision(name, arguments),
        conversation.id,
        conversation.owner_id,
        extra.get("mode", "chat"),
        Credits(),
        extra.get("current"),
    )


async def test_help_lists_groups_and_marks_code_only_commands(
    database: Database,
) -> None:
    conversation = await _conversation(database, uuid.uuid4())
    text = await _answer(database, "help", conversation)
    assert text.startswith("Polecenia dostępne w rozmowie")
    assert "`/rename" in text and "`/compact" in text
    assert "_(sesja Kod)_" in text
    assert "_(sesja Kod)_" not in await _answer(
        database, "help", conversation, mode="code"
    )


async def test_clear_and_rename(database: Database) -> None:
    owner = uuid.uuid4()
    conversation = await _conversation(database, owner, title="Stary")
    assert "Nowa rozmowa" in await _answer(database, "clear", conversation)
    assert (
        await _answer(database, "rename", conversation, "  Oferta   dla klienta ")
        == "Tytuł rozmowy: „Oferta dla klienta”."
    )
    async with database.session() as session:
        stored = await session.get(Conversation, conversation.id)
    assert stored is not None and stored.title == "Oferta dla klienta"
    assert "Podaj nowy tytuł" in await _answer(database, "rename", conversation, "   ")
    hidden = await _conversation(database, owner, incognito=True)
    assert "incognito" in await _answer(database, "rename", hidden, "Tytuł")
    ghost = Conversation(id=uuid.uuid4(), owner_id=owner)
    assert (
        await _answer(database, "rename", ghost, "Tytuł")
        == "Nie znalazłem tej rozmowy."
    )


async def test_context_and_usage_read_finished_runs(database: Database) -> None:
    owner = uuid.uuid4()
    conversation = await _conversation(database, owner)
    assert "nie ma jeszcze" in await _answer(database, "context", conversation)
    async with database.session() as session:
        run = Run(
            conversation_id=conversation.id,
            status="done",
            finished_at=utcnow(),
            usage={
                "kontekst_tokenow": 15300,
                "input_tokens": 800,
                "cache_read_input_tokens": 1200,
                "output_tokens": 450,
            },
        )
        session.add(run)
        session.add(
            Run(
                conversation_id=conversation.id,
                status="done",
                finished_at=utcnow() - timedelta(hours=1),
                usage={},
            )
        )
        await session.flush()
        session.add(ToolCall(run_id=run.id, tool_use_id="t1", name="web_search"))
    assert "15,3 tys. tokenów" in await _answer(database, "context", conversation)
    usage = await _answer(database, "usage", conversation)
    assert "- zadania: 1" in usage
    assert "tokeny wejścia: 2,0 tys. (z pamięci podręcznej: 1,2 tys.)" in usage
    assert "tokeny odpowiedzi: 450" in usage and "- kredyty: 2" in usage


async def test_status_tasks_and_agents(database: Database) -> None:
    owner = uuid.uuid4()
    conversation = await _conversation(
        database, owner, title="Raport", meta={"mode": "code", "workspace": "sklep"}
    )
    other = await _conversation(database, owner, incognito=True)
    async with database.session() as session:
        current = Run(
            conversation_id=conversation.id,
            status="running",
            started_at=utcnow() - timedelta(minutes=7),
        )
        session.add(current)
        session.add(Run(conversation_id=other.id, status="queued"))
        session.add(
            Run(conversation_id=conversation.id, status="failed", finished_at=utcnow())
        )
        session.add(
            Message(
                conversation_id=conversation.id,
                role="user",
                kind="user",
                content=[],
                meta={},
            )
        )
        await session.flush()
        session.add(
            ToolCall(
                run_id=current.id,
                tool_use_id="s1",
                name="podagent",
                input={"description": "Zbadaj ceny"},
            )
        )

    status = await _answer(database, "status", conversation)
    assert (
        "Rozmowa: **Raport**" in status
        and "- tryb: Kod" in status
        and "- projekt: sklep" in status
    )
    assert (
        "- wpisy w historii: 1" in status
        and "- zadania w toku w tej rozmowie: 1" in status
    )
    assert "- ostatnie zadanie: nieudane" in status
    assert "zadania w toku w tej rozmowie: 0" in await _answer(
        database, "status", conversation, current=current.id
    )

    tasks = await _answer(database, "tasks", conversation)
    assert "Raport (ta rozmowa) — pracuje od 7 min" in tasks
    assert "rozmowa incognito — czeka w kolejce" in tasks
    assert "Podagenci w tej rozmowie:** 1" in tasks

    agents = await _answer(database, "agents", conversation)
    assert "Pracują teraz w tej rozmowie:** 1" in agents and "- Zbadaj ceny" in agents
    assert "nie pracuje żaden podagent" in await _answer(database, "agents", other)
    lonely = await _conversation(database, uuid.uuid4())
    assert (
        await _answer(database, "tasks", lonely)
        == "Na Twoim koncie nie trwa żadne zadanie."
    )
    missing = Conversation(id=uuid.uuid4(), owner_id=owner)
    assert await _answer(database, "status", missing) == "Nie znalazłem tej rozmowy."


async def test_insights_summarize_last_thirty_days(database: Database) -> None:
    owner = uuid.uuid4()
    conversation = await _conversation(database, owner)
    async with database.session() as session:
        recent = Run(conversation_id=conversation.id, status="done")
        session.add(recent)
        session.add(
            Run(
                conversation_id=conversation.id,
                status="done",
                created_at=utcnow() - timedelta(days=40),
            )
        )
        await session.flush()
        session.add_all(
            [
                ToolCall(run_id=recent.id, tool_use_id=f"t{i}", name="web_search")
                for i in range(2)
            ]
        )
    text = await _answer(database, "insights", conversation)
    assert "- rozmowy z zadaniami: 1" in text and "- zadania: 1" in text
    assert "najczęściej używane narzędzia: web_search (2)" in text
    empty = await _answer(
        database, "insights", await _conversation(database, uuid.uuid4())
    )
    assert "- zadania: 0" in empty and "najczęściej" not in empty


async def test_other_commands_are_not_in_service(database: Database) -> None:
    conversation = await _conversation(database, uuid.uuid4())
    replaced = next(
        name
        for name in ("model", "config", "login", "doctor", "cost")
        if command(name) is not None
    )
    assert await _answer(database, replaced, conversation) == NOT_IN_SERVICE
    assert recognize("/help").command is not None


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
