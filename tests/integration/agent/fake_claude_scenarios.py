# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/fake_claude_scenarios.py
# Responsibility:   Implements fake_claude_scenarios.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Scenariusze atrapy Claude Code CLI wybierane zmienną FAKE_CLAUDE_SCENARIO."""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from fake_claude_events import (
    MCP_PREFIX,
    Input,
    assistant,
    call_tool,
    content,
    echo,
    option,
    out,
    result,
    stream,
    system,
    text_block,
    tool_result,
)


def agents_scenario(session: str, config_path: str, file_id: str) -> None:
    """Dwa podagenty: pierwszy (na pierwszym planie) konwertuje plik, drugi pracuje w tle."""
    _launch_subagents(session, file_id)
    _foreground_subagent(session, config_path, file_id)
    result(session)
    _background_subagent(session)


def _launch_subagents(session: str, file_id: str) -> None:
    out(
        {
            "type": "rate_limit_event",
            "rate_limit_info": {
                "status": "allowed",
                "unifiedWindows": {"five_hour": {"utilization": 0.95, "resetsAt": 1789834200}},
            },
            "session_id": session,
        }
    )
    first = {
        "description": "Konwersja skanu",
        "subagent_type": "pomocnik",
        "prompt": f"Zamień {file_id}",
    }
    second = {
        "description": "Opis dokumentu",
        "subagent_type": "pomocnik",
        "prompt": "Opisz dokument",
        "run_in_background": True,
    }
    stream(
        session,
        {
            "type": "content_block_start",
            "index": 0,
            "content_block": {"type": "tool_use", "id": "toolu_a1", "name": "Agent", "input": {}},
        },
    )
    assistant(
        session,
        [
            {"type": "tool_use", "id": "toolu_a1", "name": "Agent", "input": first},
            {"type": "tool_use", "id": "toolu_a2", "name": "Agent", "input": second},
        ],
    )
    system(
        session, "task_started", task_id="t1", tool_use_id="toolu_a1", description="Konwersja skanu"
    )
    launched = "Async agent launched successfully.\nagentId: a2 (internal ID)"
    tool_result(session, "toolu_a2", {"content": [{"type": "text", "text": launched}]})


def _foreground_subagent(session: str, config_path: str, file_id: str) -> None:
    assistant(session, [{"type": "text", "text": "Zamieniam skan na PNG."}], parent="toolu_a1")
    tool_input = {"file_ids": [file_id], "name": "skan.zip"}
    assistant(
        session,
        [
            {
                "type": "tool_use",
                "id": "toolu_s1",
                "name": f"{MCP_PREFIX}create_archive",
                "input": tool_input,
            }
        ],
        parent="toolu_a1",
    )
    called = asyncio.run(call_tool(config_path, "create_archive", tool_input))
    tool_result(session, "toolu_s1", called, parent="toolu_a1")
    assistant(
        session,
        [{"type": "tool_use", "id": "toolu_s2", "name": "ToolSearch", "input": {}}],
        parent="toolu_a2",
    )
    tool_result(session, "toolu_s2", {"content": "brak"}, parent="toolu_a2")
    done = "Plik PNG gotowy.\nagentId: a1\n<usage>total_tokens: 10</usage>"
    tool_result(session, "toolu_a1", {"content": [{"type": "text", "text": done}]})
    text_block(session, 1, "Pierwszy podagent skończył, czekam na drugi.")
    assistant(session, [{"type": "text", "text": "Pierwszy podagent skończył, czekam na drugi."}])


def _background_subagent(session: str) -> None:
    system(session, "task_progress", tool_use_id="toolu_a2", description="Czytam dokument")
    assistant(session, [{"type": "text", "text": "Dokument to umowa."}], parent="toolu_a2")
    system(
        session,
        "task_notification",
        task_id="a2",
        tool_use_id="toolu_a2",
        status="completed",
        summary="Dokument to umowa o świadczenie usług.",
    )
    system(
        session,
        "init",
        model="claude-opus-5",
        mcp_servers=[{"name": "nexus", "status": "connected"}],
    )


@dataclass
class Session:
    """Wywołanie atrapy: argumenty CLI, identyfikator sesji, treść zadania i wejście."""

    args: list[str]
    id: str
    prompt: str
    input: Input


def _limit(s: Session) -> int | None:
    """Konto z listy tokenów odpowiada jak CLI po limicie albo po odrzuceniu tokenu."""
    projects = os.path.join(
        os.environ.get("CLAUDE_CONFIG_DIR", "."),
        "projects",
        os.environ.get("CLAUDE_CODE_PROJECT_DIR_NAME", "atrapa"),
    )
    os.makedirs(projects, exist_ok=True)
    with open(os.path.join(projects, f"{s.id}.jsonl"), "a", encoding="utf-8") as write:
        write.write(json.dumps({"type": "user", "text": s.prompt}, ensure_ascii=False) + "\n")
    token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", "")
    message = ""
    if token in os.environ.get("FAKE_CLAUDE_LIMIT_TOKENS", "").split(","):
        message = "You've hit your session limit · resets 7:50pm (UTC)"
    elif token in os.environ.get("FAKE_CLAUDE_BAD_TOKENS", "").split(","):
        message = "Failed to authenticate. API Error: 401 · Please run /login"
    if not message:
        return None
    out(
        {
            "type": "assistant",
            "message": {
                "id": "msg_limit",
                "role": "assistant",
                "model": "<synthetic>",
                "content": [{"type": "text", "text": message}],
            },
            "session_id": s.id,
            "parent_tool_use_id": None,
        }
    )
    result(s.id, True, message)
    return 1


def _auth(s: Session) -> int | None:
    result(s.id, True, "Invalid API key · Please run /login")
    return 1


def _follow_up(s: Session) -> int | None:
    text_block(s.id, 0, "Pracuję…")
    assistant(s.id, [{"type": "text", "text": "Pracuję…"}])
    row = s.input.row(float(os.environ.get("FAKE_CLAUDE_SLEEP", "10")))
    if row is not None:
        follow_up = content(row)
        echo(s.args, s.id, follow_up)
        text_block(s.id, 1, f"Uwzględniam: {follow_up}")
        assistant(s.id, [{"type": "text", "text": f"Uwzględniam: {follow_up}"}])
    return None


def _sleep(s: Session) -> int | None:
    time.sleep(float(os.environ.get("FAKE_CLAUDE_SLEEP", "1")))
    return None


def _agents(s: Session) -> int | None:
    match = re.search(r"file_id: ([0-9a-f-]{36})", s.prompt)
    assert match, s.prompt
    agents_scenario(s.id, option(s.args, "--mcp-config"), match.group(1))
    return None


def _usage(s: Session) -> int | None:
    """Funkcja buduje turę bez wyniku ze zużyciem w odpowiedziach modelu.

    Ta sama odpowiedź przychodzi dwa razy (tak robi CLI), potem druga; razem 80 tysięcy żetonów
    wejścia i 4 tysiące
    wyjścia.
    """
    usage = {"input_tokens": 40_000, "output_tokens": 2_000, "cache_read_input_tokens": 0}
    for ident in ("msg_z1", "msg_z1", "msg_z2"):
        out(
            {
                "type": "assistant",
                "message": {
                    "id": ident,
                    "role": "assistant",
                    "model": "claude-opus-5",
                    "content": [{"type": "text", "text": "Liczę…"}],
                    "usage": usage,
                },
                "session_id": s.id,
                "parent_tool_use_id": None,
            }
        )
    time.sleep(600)
    return 0


def _background(s: Session) -> int | None:
    """Wynik tury, a w tle zostaje zadanie (na przykład serwer podglądu); potem CLI już nic nie
    robi."""
    out(
        {
            "type": "system",
            "subtype": "background_tasks_changed",
            "tasks": [{"id": "tlo_1"}],
            "session_id": s.id,
        }
    )
    text_block(s.id, 0, "Serwer podglądu działa w tle.")
    result(s.id, False, "Serwer podglądu działa w tle.")
    time.sleep(600)
    return 0


def _answer_interrupt(session: str, data: dict[str, Any]) -> None:
    out(
        {
            "type": "control_response",
            "response": {"subtype": "success", "request_id": data["request_id"], "response": {}},
        }
    )
    out(
        {
            "type": "result",
            "subtype": "error_during_execution",
            "is_error": True,
            "num_turns": 1,
            "session_id": session,
            "usage": {"input_tokens": 10, "output_tokens": 5},
        }
    )
    log = os.environ.get("FAKE_CLAUDE_LOG")
    if log:
        with open(log + ".interruptions", "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"interruption": data["request_id"]}) + "\n")


def _hang(s: Session) -> int | None:
    text_block(s.id, 0, "Pracuję…")
    if os.environ.get("FAKE_CLAUDE_NO_INTERRUPT") == "1":
        time.sleep(600)
        return 0
    while (row := s.input.row()) is not None:
        data = json.loads(row)
        if data.get("type") == "control_request" and data["request"].get("subtype") == "interrupt":
            _answer_interrupt(s.id, data)
    return 0


def _guest_browser(s: Session) -> int | None:
    """Krok browser_open odrzucony dla konta próbnego: ta sama postać wyniku, którą oddaje serwer
    MCP."""
    step_input = {"address": "https://przyklad.pl"}
    step = {
        "type": "tool_use",
        "id": "toolu_gosc",
        "name": f"{MCP_PREFIX}browser_open",
        "input": step_input,
    }
    assistant(s.id, [step])
    denial = "Przeglądarka agenta jest dostępna w planach z subskrypcją."
    outcome = {"summary": denial, "result": {"kod": "gosc", "blad": denial, "plany": "/m/plan"}}
    content_ = [{"type": "text", "text": json.dumps(outcome, ensure_ascii=False)}]
    tool_result(s.id, "toolu_gosc", {"content": content_, "is_error": False})
    return None


def _tool(s: Session) -> int | None:
    """Scenariusz zawiera rozumowanie, tekst i wywołanie narzędzia ``create_archive`` przez
    prawdziwy serwer MCP."""
    match = re.search(r"file_id: ([0-9a-f-]{36})", s.prompt)
    assert match, s.prompt
    session = s.id
    stream(session, {"type": "message_start", "message": {"id": "msg_1", "model": "claude-opus-5"}})
    stream(
        session,
        {
            "type": "content_block_start",
            "index": 0,
            "content_block": {"type": "thinking", "thinking": ""},
        },
    )
    stream(
        session,
        {
            "type": "content_block_delta",
            "index": 0,
            "delta": {"type": "thinking_delta", "thinking": "Konwertuję obraz."},
        },
    )
    assistant(session, [{"type": "thinking", "thinking": "Konwertuję obraz.", "signature": "sig"}])
    text_block(session, 1, "Zamieniam skan na PNG.")
    assistant(session, [{"type": "text", "text": "Zamieniam skan na PNG."}])
    tool_input = {"file_ids": [match.group(1)], "name": "skan.zip"}
    name = f"{MCP_PREFIX}create_archive"
    stream(
        session,
        {
            "type": "content_block_start",
            "index": 2,
            "content_block": {"type": "tool_use", "id": "toolu_1", "name": name, "input": {}},
        },
    )
    assistant(session, [{"type": "tool_use", "id": "toolu_1", "name": name, "input": tool_input}])
    called = asyncio.run(call_tool(option(s.args, "--mcp-config"), "create_archive", tool_input))
    tool_result(session, "toolu_1", called)
    return None


SCENARIOS: dict[str, Callable[[Session], int | None]] = {
    "limit": _limit,
    "auth": _auth,
    "follow_up": _follow_up,
    "sleep": _sleep,
    "agents": _agents,
    "usage": _usage,
    "background": _background,
    "hang": _hang,
    "guest_browser": _guest_browser,
    "tool": _tool,
}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
