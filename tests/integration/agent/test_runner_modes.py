# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_runner_modes.py
# Responsibility:   Implements test_runner_modes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Tryby przebiegu: podagenci jako zagnieżdżone zdarzenia i tryb Kod w katalogu projektu."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path
from typing import Any

import pytest
from nexus_agent.account_services import AccountServices, ConfiguredPlanPolicy
from nexus_agent.config import Settings
from nexus_agent.db import (
    Conversation,
    Message,
    Run,
    Setting,
    StoredFile,
    ToolCall,
)
from nexus_agent.engine.cli_constants import RATE_LIMIT_KEY
from nexus_agent.engine.runner import AgentRunner
from sqlalchemy import select, update

from support.credit_ledger import InMemoryCreditLedger
from support.run_setup import add_run, calls, events, prepare

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="grupy procesów i skrypty wykonywalne POSIX"
)


def metered(settings: Settings, ledger: InMemoryCreditLedger) -> AccountServices:
    return AccountServices(credits=ledger, plans=ConfiguredPlanPolicy(settings))


# --- podagenci, tryby rozmów, wiele sesji ----------------------------------------------------


def _assert_nested_events(evts: list[Any], results: list[Any]) -> None:
    """Zdarzenia podagentów: zagnieżdżenie, postęp, pliki i brak stanu limitów kont silnika."""
    started = [e.data for e in evts if e.type == "tool.started"]
    assert started[0]["agent"] == {
        "description": "Konwersja skanu",
        "subagent_type": "pomocnik",
        "background": False,
    }
    assert started[1]["agent"]["background"] is True
    assert (
        next(d for d in started if d["tool_use_id"] == "toolu_s1")["parent_tool_use_id"]
        == "toolu_a1"
    )
    nested_text = [
        e.data for e in evts if e.type == "text.delta" and e.data.get("parent_tool_use_id")
    ]
    assert {d["parent_tool_use_id"] for d in nested_text} == {"toolu_a1", "toolu_a2"}
    progress = [
        e.data
        for e in evts
        if e.type == "tool.progress" and e.data.get("tool_use_id") == "toolu_a2"
    ]
    assert [d["text"] for d in progress] == ["Pracuje w tle…", "Czytam dokument"]
    finished = {e.data["tool_use_id"]: e.data for e in evts if e.type == "tool.finished"}
    assert finished["toolu_s1"]["parent_tool_use_id"] == "toolu_a1"
    assert finished["toolu_a1"]["files"][0]["id"] == str(results[0].id)
    # Stan limitów kont silnika nie może dotrzeć do użytkownika żadnym zdarzeniem.
    notices = [e.data["text"] for e in evts if e.type == "notice"]
    assert not any("limitu" in text or "Claude" in text for text in notices)
    assert "ToolSearch" not in {d["name"] for d in started}


def _assert_subagent_invocation(log: Path) -> None:
    """Argumenty CLI: podagenci dostają ograniczony zestaw narzędzi i przekazują tekst."""
    (invocation,) = calls(log)
    args = invocation["args"]
    agents = json.loads(invocation["files"]["--agents"])
    assert "Agent" not in agents["pomocnik"]["tools"]
    assert "mcp__nexus__create_archive" in agents["pomocnik"]["tools"]
    assert "--forward-subagent-text" in args
    assert args[args.index("--tools") + 1] == "ToolSearch,Agent,Workflow,WebSearch,WebFetch"


async def test_subagents_become_nested_events(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "agents"
    )
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
        tool_calls = {
            call.tool_use_id: call
            for call in (
                await session.scalars(select(ToolCall).where(ToolCall.run_id == run_id))
            ).all()
        }
        results = (
            await session.scalars(select(StoredFile).where(StoredFile.origin == "result"))
        ).all()
        messages = (
            await session.scalars(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.id)
            )
        ).all()
        limits = await session.get(Setting, RATE_LIMIT_KEY)
    assert run is not None and run.status == "done", run.error if run else ""
    # Dwie tury CLI (podagent w tle) – zużycie jest sumą obu wyników.
    assert run.usage["input_tokens"] == 240 and run.usage["num_turns"] == 4
    assert set(tool_calls) == {"toolu_a1", "toolu_a2", "toolu_s1"}
    first, second, nested = tool_calls["toolu_a1"], tool_calls["toolu_a2"], tool_calls["toolu_s1"]
    assert first.name == second.name == "podagent" and nested.name == "create_archive"
    assert first.status == "done" and first.summary == "Plik PNG gotowy."
    assert second.status == "done" and second.summary == "Dokument to umowa o świadczenie usług."
    # Plik z narzędzia podagenta trafia też do wywołania podagenta (historia rozmowy).
    assert (
        len(results) == 1
        and first.output_file_ids == [str(results[0].id)] == nested.output_file_ids
    )
    assert limits is not None and json.loads(limits.value)["status"] == "allowed"

    stored = [
        block for message in messages if message.kind == "assistant" for block in message.content
    ]
    assert [block["name"] for block in stored if block["type"] == "tool_use"] == [
        "podagent",
        "podagent",
    ]
    # Tekst podagentów nie trafia do historii rozmowy głównej.
    texts = " ".join(block.get("text", "") for block in stored)
    assert "Zamieniam skan" not in texts and "Gotowe – plik PNG" in texts

    _assert_nested_events(await events(database, run_id), results)
    _assert_subagent_invocation(log)


async def test_code_mode_runs_in_project_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    project = settings.code_dir / "sklep"
    project.mkdir(parents=True)
    async with database.session() as session:
        await session.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id)
            .values(meta={"mode": "code", "workspace": "sklep"})
        )
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "done", run.error
    (invocation,) = calls(log)
    args = invocation["args"]
    assert Path(invocation["cwd"]).resolve() == project.resolve()
    assert invocation["git_author"] == settings.code_git_name
    assert args[args.index("--permission-mode") + 1] == "acceptEdits"
    assert "--add-dir" not in args
    assert "sesja programistyczna" in invocation["files"]["--append-system-prompt-file"]
    assert "Bash" in args[args.index("--tools") + 1].split(",")

    # Usunięty projekt: zadanie kończy się czytelnym błędem.
    project.rmdir()
    second = await add_run(database, conversation_id, "Dalej")
    await AgentRunner(settings, database).execute(second)
    async with database.session() as session:
        failed = await session.get(Run, second)
    assert failed is not None and failed.status == "failed" and "sklep" in failed.error


async def test_code_mode_refuses_project_of_another_account(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Rozmowa konta klienta nie uruchomi agenta w projekcie właściciela instalacji."""
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    (settings.code_dir / "sklep").mkdir(parents=True)
    async with database.session() as session:
        await session.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id)
            .values(meta={"mode": "code", "workspace": "sklep"}, owner_id=uuid.uuid4())
        )
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and "sklep" in run.error
    assert not log.exists(), "agent nie może wystartować w cudzym projekcie"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
