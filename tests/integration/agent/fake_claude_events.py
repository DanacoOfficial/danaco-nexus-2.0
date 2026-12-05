# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/fake_claude_events.py
# Responsibility:   Implements fake_claude_events.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Zdarzenia stream-json atrapy CLI: zapis na wyjście, odczyt wejścia i wywołanie serwera MCP."""

from __future__ import annotations

import json
import os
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
    """Klasa czyta wiadomości ze standardowego wejścia (JSON w wierszu), z czekaniem ograniczonym
    czasem."""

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
    """Funkcja zwraca tekst wiadomości użytkownika z wiersza stream-json."""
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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
