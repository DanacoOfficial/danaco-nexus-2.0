"""Atrapa Claude Code CLI dla testów (``claude -p --output-format stream-json``).

Wypisuje zdarzenia w formacie CLI i – w scenariuszu ``tool`` – naprawdę
uruchamia serwer MCP z ``--mcp-config`` oraz wywołuje przez niego narzędzie
``create_archive`` dla pierwszego ``file_id`` z treści zadania (narzędzie widoczne dla agenta, oddaje plik).

Scenariusz ``agents`` odtwarza strumień z podagentami (zdarzenia z
``parent_tool_use_id``, podagent w tle z ``task_notification``, dwie tury
i dwa wyniki), a podagent wywołuje narzędzie przez prawdziwy serwer MCP.

Wejście jak w prawdziwym CLI z ``--input-format stream-json``: pierwsza wiadomość to
treść zadania, kolejne to dopiski z czasu pracy. Atrapa oddaje ich echo
(``--replay-user-messages``); po wyniku czeka na następne wiadomości aż do końca wejścia
i każdą obsługuje nową turą. Scenariusz ``dopisek`` w połowie pracy czeka do
``FAKE_CLAUDE_SLEEP`` sekund na dopisek i wplata go w bieżącą turę.

Sterowanie zmiennymi: ``FAKE_CLAUDE_SCENARIO`` (``tool``, ``agents``, ``text``,
``sleep``, ``auth``, ``hang``, ``zuzycie``, ``tlo``, ``crash``, ``dopisek``, ``limit``,
``przegladarka-gosc``), ``FAKE_CLAUDE_SLEEP`` (sekundy dla ``sleep`` i ``dopisek``)
i ``FAKE_CLAUDE_LOG`` (plik JSONL z argumentami wywołań).

Scenariusz ``limit``: konto, którego token jest na liście ``FAKE_CLAUDE_LIMIT_TOKENY`` (po
przecinku), odpowiada jak CLI po wyczerpaniu limitu (syntetyczna odpowiedź i wynik z błędem);
``FAKE_CLAUDE_ZLE_TOKENY`` — jak po odrzuceniu tokenu. Pozostałe konta pracują jak w ``text``.
Jak prawdziwe CLI atrapa zapisuje sesję w
``<CLAUDE_CONFIG_DIR>/projects/<CLAUDE_CODE_PROJECT_DIR_NAME>/<id>.jsonl``.

Scenariusz ``hang`` obsługuje żądanie sterujące ``interrupt`` na wejściu jak prawdziwe CLI:
odpowiada ``control_response``, kończy turę wynikiem ``error_during_execution`` i wychodzi po
zamknięciu wejścia (``FAKE_CLAUDE_BEZ_INTERRUPT=1`` — ignoruje żądanie, jak stare CLI).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import select
import sys
import time
from typing import Any

MCP_PREFIX = "mcp__nexus__"


def out(event: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(event, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def option(args: list[str], name: str) -> str:
    return args[args.index(name) + 1] if name in args else ""


PLIKI_FLAG = (
    "--system-prompt-file",
    "--append-system-prompt-file",
    "--append-subagent-system-prompt-file",
    "--settings",
    "--agents",
)


def czytaj(sciezka: str) -> str:
    try:
        with open(sciezka, encoding="utf-8") as plik:
            return plik.read()
    except OSError:
        return ""


def stream(session: str, event: dict[str, Any]) -> None:
    out({"type": "stream_event", "event": event, "session_id": session, "parent_tool_use_id": None})


def text_block(session: str, index: int, text: str) -> None:
    stream(
        session,
        {"type": "content_block_start", "index": index, "content_block": {"type": "text", "text": ""}},
    )
    half = len(text) // 2
    for part in (text[:half], text[half:]):
        stream(
            session,
            {"type": "content_block_delta", "index": index, "delta": {"type": "text_delta", "text": part}},
        )
    stream(session, {"type": "content_block_stop", "index": index})


def assistant(session: str, content: list[dict[str, Any]], parent: str | None = None) -> None:
    out(
        {
            "type": "assistant",
            "message": {"id": "msg_1", "role": "assistant", "model": "claude-opus-5", "content": content},
            "session_id": session,
            "parent_tool_use_id": parent,
        }
    )


def tool_result(session: str, tool_use_id: str, result: dict[str, Any], parent: str | None = None) -> None:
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
    first = {"description": "Konwersja skanu", "subagent_type": "pomocnik", "prompt": f"Zamień {file_id}"}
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
    system(session, "task_started", task_id="t1", tool_use_id="toolu_a1", description="Konwersja skanu")
    tool_result(
        session,
        "toolu_a2",
        {
            "content": [
                {"type": "text", "text": "Async agent launched successfully.\nagentId: a2 (internal ID)"}
            ]
        },
    )
    assistant(session, [{"type": "text", "text": "Zamieniam skan na PNG."}], parent="toolu_a1")
    tool_input = {"file_ids": [file_id], "name": "skan.zip"}
    assistant(
        session,
        [{"type": "tool_use", "id": "toolu_s1", "name": f"{MCP_PREFIX}create_archive", "input": tool_input}],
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
    tool_result(
        session,
        "toolu_a1",
        {
            "content": [
                {"type": "text", "text": "Plik PNG gotowy.\nagentId: a1\n<usage>total_tokens: 10</usage>"}
            ]
        },
    )
    text_block(session, 1, "Pierwszy podagent skończył, czekam na drugi.")
    assistant(session, [{"type": "text", "text": "Pierwszy podagent skończył, czekam na drugi."}])
    result(session)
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
    system(session, "init", model="claude-opus-5", mcp_servers=[{"name": "nexus", "status": "connected"}])


def result(session: str, is_error: bool = False, text: str = "Gotowe.", subtype: str = "success") -> None:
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


class Wejscie:
    """Wiadomości ze standardowego wejścia (JSON w wierszu), z czekaniem ograniczonym czasem."""

    def __init__(self) -> None:
        self.bufor = b""
        self.koniec = False

    def wiersz(self, czas: float | None = None) -> str | None:
        """Następny wiersz; ``None`` na końcu wejścia albo gdy minął czas."""
        termin = None if czas is None else time.monotonic() + czas
        while b"\n" not in self.bufor and not self.koniec:
            zostalo = None if termin is None else max(0.0, termin - time.monotonic())
            gotowe, _, _ = select.select([0], [], [], zostalo)
            if not gotowe:
                return None
            dane = os.read(0, 65536)
            if not dane:
                self.koniec = True
            self.bufor += dane
        if not self.bufor:
            return None
        wiersz, _, self.bufor = self.bufor.partition(b"\n")
        return wiersz.decode("utf-8")


def tresc(wiersz: str) -> str:
    """Tekst wiadomości użytkownika z wiersza stream-json."""
    content = json.loads(wiersz)["message"]["content"]
    if isinstance(content, str):
        return content
    return "\n".join(block.get("text", "") for block in content if isinstance(block, dict))


def echo(args: list[str], session: str, tekst: str) -> None:
    if "--replay-user-messages" in args:
        out(
            {
                "type": "user",
                "message": {"role": "user", "content": [{"type": "text", "text": tekst}]},
                "session_id": session,
                "parent_tool_use_id": None,
                "isReplay": True,
            }
        )


def main() -> int:
    args = sys.argv[1:]
    wejscie = Wejscie()
    pierwszy = wejscie.wiersz()
    prompt = tresc(pierwszy) if pierwszy else ""
    log = os.environ.get("FAKE_CLAUDE_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "args": args,
                        "prompt": prompt,
                        "token": os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", ""),
                        "api_key_present": "ANTHROPIC_API_KEY" in os.environ,
                        "config_dir": os.environ.get("CLAUDE_CONFIG_DIR", ""),
                        "cwd": os.getcwd(),
                        "git_author": os.environ.get("GIT_AUTHOR_NAME", ""),
                        "project_dir_name": os.environ.get("CLAUDE_CODE_PROJECT_DIR_NAME", ""),
                        "srodowisko": {
                            k: v
                            for k, v in os.environ.items()
                            if k.startswith(("CLAUDE_", "DISABLE_")) and k != "CLAUDE_CODE_OAUTH_TOKEN"
                        },
                        # Treść plików z flag runnera — katalog zadania znika po przebiegu.
                        "pliki": {
                            flaga: czytaj(option(args, flaga)) for flaga in PLIKI_FLAG if flaga in args
                        },
                    }
                )
                + "\n"
            )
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
    if scenario == "limit":
        projekty = os.path.join(
            os.environ.get("CLAUDE_CONFIG_DIR", "."),
            "projects",
            os.environ.get("CLAUDE_CODE_PROJECT_DIR_NAME", "atrapa"),
        )
        os.makedirs(projekty, exist_ok=True)
        with open(os.path.join(projekty, f"{session}.jsonl"), "a", encoding="utf-8") as zapis:
            zapis.write(json.dumps({"type": "user", "text": prompt}, ensure_ascii=False) + "\n")
        token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", "")
        komunikat = ""
        if token in os.environ.get("FAKE_CLAUDE_LIMIT_TOKENY", "").split(","):
            komunikat = "You've hit your session limit · resets 7:50pm (UTC)"
        elif token in os.environ.get("FAKE_CLAUDE_ZLE_TOKENY", "").split(","):
            komunikat = "Failed to authenticate. API Error: 401 · Please run /login"
        if komunikat:
            out(
                {
                    "type": "assistant",
                    "message": {
                        "id": "msg_limit",
                        "role": "assistant",
                        "model": "<synthetic>",
                        "content": [{"type": "text", "text": komunikat}],
                    },
                    "session_id": session,
                    "parent_tool_use_id": None,
                }
            )
            result(session, True, komunikat)
            return 1
    if scenario == "auth":
        result(session, True, "Invalid API key · Please run /login")
        return 1
    if scenario == "dopisek":
        text_block(session, 0, "Pracuję…")
        assistant(session, [{"type": "text", "text": "Pracuję…"}])
        wiersz = wejscie.wiersz(float(os.environ.get("FAKE_CLAUDE_SLEEP", "10")))
        if wiersz is not None:
            dopisek = tresc(wiersz)
            echo(args, session, dopisek)
            text_block(session, 1, f"Uwzględniam: {dopisek}")
            assistant(session, [{"type": "text", "text": f"Uwzględniam: {dopisek}"}])
    if scenario == "sleep":
        time.sleep(float(os.environ.get("FAKE_CLAUDE_SLEEP", "1")))
    if scenario == "agents":
        match = re.search(r"file_id: ([0-9a-f-]{36})", prompt)
        assert match, prompt
        agents_scenario(session, option(args, "--mcp-config"), match.group(1))
    if scenario == "zuzycie":
        # Tura bez wyniku ze zużyciem w odpowiedziach modelu: ta sama odpowiedź przychodzi
        # dwa razy (tak robi CLI), potem druga; razem 80 tys. żetonów wejścia i 4 tys. wyjścia.
        zuzycie = {"input_tokens": 40_000, "output_tokens": 2_000, "cache_read_input_tokens": 0}
        for ident in ("msg_z1", "msg_z1", "msg_z2"):
            out(
                {
                    "type": "assistant",
                    "message": {
                        "id": ident,
                        "role": "assistant",
                        "model": "claude-opus-5",
                        "content": [{"type": "text", "text": "Liczę…"}],
                        "usage": zuzycie,
                    },
                    "session_id": session,
                    "parent_tool_use_id": None,
                }
            )
        time.sleep(600)
        return 0
    if scenario == "tlo":
        # Wynik tury, a w tle zostaje zadanie (np. serwer podglądu); potem CLI już nic nie robi.
        out(
            {
                "type": "system",
                "subtype": "background_tasks_changed",
                "tasks": [{"id": "tlo_1"}],
                "session_id": session,
            }
        )
        text_block(session, 0, "Serwer podglądu działa w tle.")
        result(session, False, "Serwer podglądu działa w tle.")
        time.sleep(600)
        return 0
    if scenario == "hang":
        text_block(session, 0, "Pracuję…")
        if os.environ.get("FAKE_CLAUDE_BEZ_INTERRUPT") == "1":
            time.sleep(600)
            return 0
        while (wiersz := wejscie.wiersz()) is not None:
            dane = json.loads(wiersz)
            if dane.get("type") == "control_request" and dane["request"].get("subtype") == "interrupt":
                out(
                    {
                        "type": "control_response",
                        "response": {"subtype": "success", "request_id": dane["request_id"], "response": {}},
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
                    with open(log + ".przerwania", "a", encoding="utf-8") as handle:
                        handle.write(json.dumps({"przerwanie": dane["request_id"]}) + "\n")
        return 0
    if scenario == "przegladarka-gosc":
        # Krok browser_open odrzucony dla konta próbnego: ta sama postać wyniku, którą oddaje serwer MCP.
        wejscie_kroku = {"adres": "https://przyklad.pl"}
        assistant(
            session,
            [
                {
                    "type": "tool_use",
                    "id": "toolu_gosc",
                    "name": f"{MCP_PREFIX}browser_open",
                    "input": wejscie_kroku,
                }
            ],
        )
        odmowa = "Przeglądarka agenta jest dostępna w planach z subskrypcją."
        wynik = {"summary": odmowa, "result": {"kod": "gosc", "blad": odmowa, "plany": "/m/plan"}}
        tool_result(
            session,
            "toolu_gosc",
            {"content": [{"type": "text", "text": json.dumps(wynik, ensure_ascii=False)}], "is_error": False},
        )
    if scenario == "tool":
        match = re.search(r"file_id: ([0-9a-f-]{36})", prompt)
        assert match, prompt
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
        stream(
            session,
            {
                "type": "content_block_start",
                "index": 2,
                "content_block": {
                    "type": "tool_use",
                    "id": "toolu_1",
                    "name": f"{MCP_PREFIX}create_archive",
                    "input": {},
                },
            },
        )
        assistant(
            session,
            [
                {
                    "type": "tool_use",
                    "id": "toolu_1",
                    "name": f"{MCP_PREFIX}create_archive",
                    "input": tool_input,
                }
            ],
        )
        called = asyncio.run(call_tool(option(args, "--mcp-config"), "create_archive", tool_input))
        out(
            {
                "type": "user",
                "message": {
                    "role": "user",
                    "content": [{"type": "tool_result", "tool_use_id": "toolu_1", **called}],
                },
                "session_id": session,
                "parent_tool_use_id": None,
            }
        )
    text_block(session, 0, "Gotowe – plik PNG jest do pobrania.")
    assistant(session, [{"type": "text", "text": "Gotowe – plik PNG jest do pobrania."}])
    result(session)
    # Jak prawdziwe CLI: po wyniku kolejne wiadomości z wejścia otwierają nowe tury.
    while (wiersz := wejscie.wiersz()) is not None:
        tekst = tresc(wiersz)
        echo(args, session, tekst)
        text_block(session, 0, f"Po wyniku: {tekst}")
        assistant(session, [{"type": "text", "text": f"Po wyniku: {tekst}"}])
        result(session)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
