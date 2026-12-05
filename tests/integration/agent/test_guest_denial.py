# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_guest_denial.py
# Responsibility:   Implements test_guest_denial.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Odmowa kroku ``browser_*`` dla konta próbnego trafia do czatu jako pole ``data`` (przycisk
„Zobacz plany”).

Runner dopisuje ``data`` do zdarzenia ``tool.finished``, a historia rozmowy (``build_turns``)
odtwarza je z zapisanych wyników narzędzi, więc przycisk wraca po odświeżeniu czatu.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from nexus_agent.db import Message, Run, ToolCall
from nexus_agent.engine.runner import AgentRunner
from nexus_agent.engine.stream_parser import denial_data
from nexus_agent_api.turns import build_turns
from sqlalchemy import select

from support.run_setup import events, prepare

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="grupy procesów i skrypty wykonywalne POSIX"
)

DENIAL = {"kod": "gosc", "plany": "/m/plan"}


def _block(result: object, *, error: bool = False) -> dict[str, object]:
    return {
        "type": "tool_result",
        "tool_use_id": "t1",
        "content": [{"type": "text", "text": json.dumps(result)}],
        "is_error": error,
    }


def test_denial_data_only_with_guest_code_and_without_rest_of_result() -> None:
    denial = {
        "summary": "s",
        "result": {"kod": "gosc", "blad": "tekst", "plany": "/m/plan", "inne": 1},
    }
    assert denial_data(_block(denial)) == DENIAL
    assert (
        denial_data(_block({"summary": "s", "result": {"kod": "inny", "plany": "/m/plan"}})) is None
    )
    assert denial_data(_block({"summary": "s", "result": {"adres": "https://a.pl"}})) is None
    assert denial_data(_block({"summary": "s"})) is None
    assert denial_data({"type": "tool_result", "content": "to nie jest JSON"}) is None
    assert (
        denial_data({"type": "tool_result", "content": [{"type": "text", "text": "[1, 2]"}]})
        is None
    )


async def test_browser_step_for_guest_carries_data_in_event_and_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "guest_browser"
    )
    await AgentRunner(settings, database).execute(run_id)
    recorded_events = await events(database, run_id)
    finished = next(e.data for e in recorded_events if e.type == "tool.finished")
    assert finished["name"] == "browser_open"
    assert finished["data"] == DENIAL
    assert finished["summary"].startswith("Przeglądarka agenta jest dostępna")

    async with database.session() as session:
        run = await session.get(Run, run_id)
        messages = list(
            (
                await session.scalars(
                    select(Message)
                    .where(Message.conversation_id == conversation_id)
                    .order_by(Message.id)
                )
            ).all()
        )
        calls = {
            call.tool_use_id: call
            for call in (
                await session.scalars(select(ToolCall).where(ToolCall.run_id == run_id))
            ).all()
        }
    assert run is not None and run.status == "done", run.error if run else ""
    turns = build_turns(messages, {}, calls, {run_id: run})
    positions = [item for turn in turns if turn["type"] == "assistant" for item in turn["items"]]
    step = next(item for item in positions if item["kind"] == "tool")
    assert step["name"] == "browser_open" and step["data"] == DENIAL

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
