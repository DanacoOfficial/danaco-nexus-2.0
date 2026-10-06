"""Atrapa Claude Code CLI dla testów (``claude -p --output-format stream-json``).

Wypisuje zdarzenia w formacie CLI i – w scenariuszu ``tool`` – naprawdę
uruchamia serwer MCP z ``--mcp-config`` oraz wywołuje przez niego narzędzie
``create_archive`` dla pierwszego ``file_id`` z treści zadania (narzędzie widoczne dla agenta,
oddaje plik).

Scenariusz ``agents`` odtwarza strumień z podagentami (zdarzenia z
``parent_tool_use_id``, podagent w tle z ``task_notification``, dwie tury
i dwa wyniki), a podagent wywołuje narzędzie przez prawdziwy serwer MCP.

Wejście jak w prawdziwym CLI z ``--input-format stream-json``: pierwsza wiadomość to
treść zadania, kolejne to dopiski z czasu pracy. Atrapa oddaje ich echo
(``--replay-user-messages``); po wyniku czeka na następne wiadomości aż do końca wejścia
i każdą obsługuje nową turą. Scenariusz ``follow_up`` w połowie pracy czeka do
``FAKE_CLAUDE_SLEEP`` sekund na dopisek i wplata go w bieżącą turę.

Sterowanie zmiennymi: ``FAKE_CLAUDE_SCENARIO`` (``tool``, ``agents``, ``text``,
``sleep``, ``auth``, ``hang``, ``usage``, ``background``, ``crash``, ``follow_up``, ``limit``,
``guest_browser``), ``FAKE_CLAUDE_SLEEP`` (sekundy dla ``sleep`` i ``follow_up``)
i ``FAKE_CLAUDE_LOG`` (plik JSONL z argumentami wywołań).

Scenariusz ``limit``: konto, którego token jest na liście ``FAKE_CLAUDE_LIMIT_TOKENS`` (po
przecinku), odpowiada jak CLI po wyczerpaniu limitu (syntetyczna odpowiedź i wynik z błędem);
``FAKE_CLAUDE_BAD_TOKENS`` — jak po odrzuceniu tokenu. Pozostałe konta pracują jak w ``text``.
Jak prawdziwe CLI atrapa zapisuje sesję w
``<CLAUDE_CONFIG_DIR>/projects/<CLAUDE_CODE_PROJECT_DIR_NAME>/<id>.jsonl``.

Scenariusz ``hang`` obsługuje żądanie sterujące ``interrupt`` na wejściu jak prawdziwe CLI:
odpowiada ``control_response``, kończy turę wynikiem ``error_during_execution`` i wychodzi po
zamknięciu wejścia (``FAKE_CLAUDE_NO_INTERRUPT=1`` — ignoruje żądanie, jak stare CLI).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import select
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

MCP_PREFIX = "mcp__nexus__"


def out(event: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(event, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def option(args: list[str], name: str) -> str:
    return args[args.index(name) + 1] if name in args else ""


FLAG_FILES = (
    "--system-prompt-file",
    "--append-system-prompt-file",
    "--append-subagent-system-prompt-file",
    "--settings",
    "--agents",
)


def read(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as file:
            return file.read()
    except OSError:
        return ""


def stream(session: str, event: dict[str, Any]) -> None:
    out({"type": "stream_event", "event": event, "session_id": session, "parent_tool_use_id": None})


def text_block(session: str, index: int, text: str) -> None:
    stream(
        session,
        {
            "type": "content_block_start",
            "index": index,
            "content_block": {"type": "text", "text": ""},
        },
    )
    half = len(text) // 2
    for part in (text[:half], text[half:]):
        stream(
            session,
            {
                "type": "content_block_delta",
                "index": index,
                "delta": {"type": "text_delta", "text": part},
            },
        )
    stream(session, {"type": "content_block_stop", "index": index})


def assistant(session: str, content: list[dict[str, Any]], parent: str | None = None) -> None:
    out(
        {
            "type": "assistant",
            "message": {
                "id": "msg_1",
                "role": "assistant",
                "model": "claude-opus-5",
                "content": content,
            },
            "session_id": session,
            "parent_tool_use_id": parent,
        }
    )


def tool_result(
    session: str, tool_use_id: str, result: dict[str, Any], parent: str | None = None
) -> None:
    out(
        {
            "type": "user",
            "message": {
                "role": "user",
                "content": [{"type": "tool_result", "tool_use_id": tool_use_id, **result}],
            },
            "session_id": session,
            "parent_tool_use_id": parent,
        }
    )


def system(session: str, subtype: str, **data: Any) -> None:
    out({"type": "system", "subtype": subtype, "session_id": session, **data})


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


def result(
    session: str, is_error: bool = False, text: str = "Gotowe.", subtype: str = "success"
) -> None:
    out(
        {
            "type": "result",
            "subtype": subtype,
            "is_error": is_error,
            "result": text,
            "num_turns": 2,
            "duration_ms": 1234,
            "total_cost_usd": 0.01,
            "usage": {
                "input_tokens": 120,
                "output_tokens": 30,
                "cache_read_input_tokens": 80,
                "cache_creation_input_tokens": 0,
            },
            "session_id": session,
        }
    )


async def call_tool(config_path: str, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    with open(config_path, encoding="utf-8") as handle:
        server = json.load(handle)["mcpServers"]["nexus"]
    parameters = StdioServerParameters(
        command=server["command"], args=server["args"], env={**os.environ, **server.get("env", {})}
    )
    async with stdio_client(parameters) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await session.list_tools()
            assert any(tool.name == name for tool in tools.tools)
            called = await session.call_tool(name, arguments)
    content = []
    for part in called.content:
        if part.type == "text":
            content.append({"type": "text", "text": part.text})
        elif part.type == "image":
            content.append(
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": part.mime_type, "data": part.data},
                }
            )
    return {"content": content, "is_error": bool(called.is_error)}


class Input:
    """Wiadomości ze standardowego wejścia (JSON w wierszu), z czekaniem ograniczonym czasem."""

    def __init__(self) -> None:
        self.buffer = b""
        self.end = False

    def row(self, timeout_s: float | None = None) -> str | None:
        """Następny wiersz; ``None`` na końcu wejścia albo gdy minął czas."""
        deadline = None if timeout_s is None else time.monotonic() + timeout_s
        while b"\n" not in self.buffer and not self.end:
            remained = None if deadline is None else max(0.0, deadline - time.monotonic())
            ready, _, _ = select.select([0], [], [], remained)
            if not ready:
                return None
            data = os.read(0, 65536)
            if not data:
                self.end = True
            self.buffer += data
        if not self.buffer:
            return None
        row, _, self.buffer = self.buffer.partition(b"\n")
        return row.decode("utf-8")


def content(row: str) -> str:
    """Tekst wiadomości użytkownika z wiersza stream-json."""
    content = json.loads(row)["message"]["content"]
    if isinstance(content, str):
        return content
    return "\n".join(block.get("text", "") for block in content if isinstance(block, dict))


def echo(args: list[str], session: str, text: str) -> None:
    if "--replay-user-messages" in args:
        out(
            {
                "type": "user",
                "message": {"role": "user", "content": [{"type": "text", "text": text}]},
                "session_id": session,
                "parent_tool_use_id": None,
                "isReplay": True,
            }
        )


@dataclass
class Session:
    """Wywołanie atrapy: argumenty CLI, identyfikator sesji, treść zadania i wejście."""

    args: list[str]
    id: str
    prompt: str
    input: Input


def _write_invocation_log(args: list[str], prompt: str) -> None:
    """Dopisuje wywołanie do pliku ``FAKE_CLAUDE_LOG`` (argumenty, środowisko i treść plików z
    flag)."""
    log = os.environ.get("FAKE_CLAUDE_LOG")
    if not log:
        return
    environment = {
        k: v
        for k, v in os.environ.items()
        if k.startswith(("CLAUDE_", "DISABLE_")) and k != "CLAUDE_CODE_OAUTH_TOKEN"
    }
    record = {
        "args": args,
        "prompt": prompt,
        "token": os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", ""),
        "api_key_present": "ANTHROPIC_API_KEY" in os.environ,
        "config_dir": os.environ.get("CLAUDE_CONFIG_DIR", ""),
        "cwd": os.getcwd(),
        "git_author": os.environ.get("GIT_AUTHOR_NAME", ""),
        "project_dir_name": os.environ.get("CLAUDE_CODE_PROJECT_DIR_NAME", ""),
        "environment": environment,
        # Treść plików z flag runnera — katalog zadania znika po przebiegu.
        "files": {flag: read(option(args, flag)) for flag in FLAG_FILES if flag in args},
    }
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")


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
    """Tura bez wyniku ze zużyciem w odpowiedziach modelu.

    Ta sama odpowiedź przychodzi dwa razy (tak robi CLI), potem druga; razem 80 tys. żetonów
    wejścia i 4 tys. wyjścia.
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
    """Wynik tury, a w tle zostaje zadanie (np. serwer podglądu); potem CLI już nic nie robi."""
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
    """Rozumowanie, tekst i wywołanie narzędzia ``create_archive`` przez prawdziwy serwer MCP."""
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


def main() -> int:
    args = sys.argv[1:]
    input_ = Input()
    first = input_.row()
    prompt = content(first) if first else ""
    _write_invocation_log(args, prompt)
    session = option(args, "--session-id") or option(args, "--resume")
    scenario = os.environ.get("FAKE_CLAUDE_SCENARIO", "tool")
    if scenario == "crash":
        sys.stderr.write("TypeError: nieoczekiwany błąd\n")
        return 1
    out(
        {
            "type": "system",
            "subtype": "init",
            "session_id": session,
            "model": option(args, "--model"),
            "tools": [f"{MCP_PREFIX}create_archive", "ToolSearch"],
            "mcp_servers": [{"name": "nexus", "status": "connected"}],
        }
    )
    echo(args, session, prompt)
    handler = SCENARIOS.get(scenario)
    if handler is not None:
        code = handler(Session(args, session, prompt, input_))
        if code is not None:
            return code
    text_block(session, 0, "Gotowe – plik PNG jest do pobrania.")
    assistant(session, [{"type": "text", "text": "Gotowe – plik PNG jest do pobrania."}])
    result(session)
    # Jak prawdziwe CLI: po wyniku kolejne wiadomości z wejścia otwierają nowe tury.
    while (row := input_.row()) is not None:
        text = content(row)
        echo(args, session, text)
        text_block(session, 0, f"Po wyniku: {text}")
        assistant(session, [{"type": "text", "text": f"Po wyniku: {text}"}])
        result(session)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
