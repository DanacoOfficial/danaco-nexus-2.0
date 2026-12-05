# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/run_usage.py
# Responsibility:   Implements run_usage.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Zużycie, czas i komunikaty przebiegu: pomocnicze funkcje rozliczenia i opisu wyniku."""

from __future__ import annotations

import asyncio
import contextlib
import os
import signal
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any

from nexus_agent.db import (
    Conversation,
    Message,
    utcnow,
)
from nexus_agent.engine.cli_constants import TERMINATE_GRACE_SECONDS, VOICE_INSTRUCTION
from nexus_agent.engine.run_errors import CliFailure
from nexus_agent.engine.run_state import RunState
from nexus_agent.engine.stream_parser import friendly_error
from nexus_agent.sandbox import bwrap_overlay

#: Klucz ``Conversation.meta`` z kontem Claude, na którym pracuje rozmowa (przyklejanie przy
#: rotacji).
CONVERSATION_ACCOUNT_KEY = "konto_claude"


def conversation_account(conversation: Conversation | None) -> str | None:
    name = (
        (conversation.meta or {}).get(CONVERSATION_ACCOUNT_KEY)
        if conversation is not None
        else None
    )
    return name if isinstance(name, str) and name else None


def status_text(status: str) -> str:
    return {"done": "Zakończono", "cancelled": "Anulowano"}.get(status, "Nie powiodło się")


def messages_text(message: Message) -> str:
    """Funkcja zwraca tekst wiadomości użytkownika (bloki tekstowe), bez dopisków runnera."""
    return "\n".join(
        block.get("text", "")
        for block in message.content
        if isinstance(block, dict) and block.get("type") == "text"
    ).strip()


def from_voice(message: Message, text: str) -> str:
    """Treść dla CLI z uwagą o rozmowie głosowej, gdy wiadomość przyszła głosem."""
    if (message.meta or {}).get("voice"):
        return f"{VOICE_INSTRUCTION}\n\n{text}"
    return text


def prompt_text(message: Message | None) -> str:
    if message is None:
        raise CliFailure("brak wiadomości użytkownika dla zadania")
    return from_voice(message, messages_text(message))


def call_usage(result: dict[str, Any]) -> dict[str, Any]:
    usage = result.get("usage") or {}
    summary: dict[str, Any] = {
        name: int(usage.get(name) or 0)
        for name in (
            "input_tokens",
            "output_tokens",
            "cache_read_input_tokens",
            "cache_creation_input_tokens",
        )
    }
    for name in ("num_turns", "duration_ms", "total_cost_usd"):
        if name in result:
            summary[name] = result[name]
    return summary


def usage_total(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Zużycie wszystkich tur przebiegu (podagenci w tle wydłużają przebieg o kolejne tury)."""
    total: dict[str, Any] = {}
    for result in results:
        for name, value in call_usage(result).items():
            if name == "total_cost_usd":
                # CLI podaje koszt narastająco w obrębie procesu.
                total[name] = value
            elif isinstance(value, int | float):
                total[name] = total.get(name, 0) + value
    return total


def seconds_from(moment: datetime | None) -> float:
    """Ile sekund minęło od chwili zapisanej w bazie (0, gdy jej nie ma)."""
    return 0.0 if moment is None else (utcnow() - moment).total_seconds()


def time_in_words(seconds: int) -> str:
    """Funkcja zwraca zapis „6 h” albo „90 min” — do komunikatów dla użytkownika."""
    if seconds >= 3600 and seconds % 3600 == 0:
        return f"{seconds // 3600} h"
    return f"{max(1, seconds // 60)} min"


def remember_usage(state: RunState, message: dict[str, Any]) -> None:
    """Zużycie jednego wywołania modelu; tę samą odpowiedź CLI potrafi przysłać kilka razy."""
    usage = message.get("usage")
    if isinstance(usage, dict) and message.get("id"):
        state.turn_usage[str(message["id"])] = usage
        # Wejście ostatniego wywołania (z cache) to wielkość kontekstu agenta w tej chwili.
        context = sum(
            int(usage.get(key) or 0)
            for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
        )
        if context:
            state.context = context


def run_usage(state: RunState) -> dict[str, Any]:
    """Funkcja zwraca zużycie przebiegu razem z bieżącą, niedokończoną turą (przerwanie,
    zatrzymanie)."""
    turns = list(state.results)
    if state.turn_usage:
        turn: dict[str, Any] = {}
        for usage in state.turn_usage.values():
            for name, value in usage.items():
                if isinstance(value, int | float):
                    turn[name] = turn.get(name, 0) + value
        turns.append({"usage": turn})
    result = usage_total(turns)
    if state.context:
        result["kontekst_tokenow"] = state.context
    return result


def error_text(result: dict[str, Any]) -> str:
    """Treść błędu z wyniku CLI: odpowiedź, lista błędów i koniec wyjścia błędów."""
    return " ".join(
        str(part)
        for part in (
            result.get("result"),
            " ".join(result.get("errors") or []),
            result.get("stderr"),
        )
        if part
    )


def result_error(result: dict[str, Any]) -> str:
    subtype = result.get("subtype", "")
    if subtype == "error_max_turns":
        return "Osiągnięto limit kroków agenta dla jednego zadania."
    return friendly_error(error_text(result) or subtype)


def content_text(content: list[dict[str, Any]]) -> str:
    return " ".join(
        str(block.get("text") or "") for block in content if block.get("type") == "text"
    )


def renewal(info: dict[str, Any]) -> float | None:
    """Funkcja zwraca najpóźniejszą chwilę odnowienia limitu z ``rate_limit_event`` (sekundy epoki)
    albo ``None``."""
    moment = [info.get("resetsAt")]
    windows = info.get("unifiedWindows")
    if isinstance(windows, dict):
        moment += [
            window.get("resetsAt") for window in windows.values() if isinstance(window, dict)
        ]
    counts = [float(c) for c in moment if isinstance(c, int | float) and not isinstance(c, bool)]
    return max(counts) if counts else None


def before_next_trial(state: RunState) -> None:
    """Stan przebiegu gotowy na kolejny proces CLI (zużycie i wywołania zostają)."""
    state.result = None
    state.input_ = None
    state.closed_input = False
    state.confirmed_prompt = False
    state.in_route.clear()
    state.background = False
    state.after_result = False
    state.last_event = time.monotonic()
    # Nowy proces przysyła własne „init” (stan serwera MCP trzeba zgłosić od nowa).
    state.init_seen = False


async def collect_lines(stream: asyncio.StreamReader | None, tail: deque[str]) -> None:
    if stream is None:
        return
    while True:
        line = await stream.readline()
        if not line:
            return
        tail.append(line.decode("utf-8", "replace").rstrip())


async def terminate(process: asyncio.subprocess.Process) -> None:
    """Kończy CLI wraz z procesami potomnymi (serwer MCP, podagenci, programy narzędzi)."""
    if process.returncode is not None:
        return
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(process.pid, signal.SIGTERM)
    try:
        await asyncio.wait_for(process.wait(), TERMINATE_GRACE_SECONDS)
    except TimeoutError:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(process.pid, signal.SIGKILL)
        await process.wait()


def remove_tree(path: Path) -> None:
    # Także katalogi robocze warstw overlay (prawa 000) — inaczej katalog zadania zostałby.
    bwrap_overlay.delete_tree(path)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
