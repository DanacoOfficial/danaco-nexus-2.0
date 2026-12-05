# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/run_stream.py
# Responsibility:   Implements run_stream.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Tłumaczenie strumienia zdarzeń CLI na zdarzenia interfejsu, historię i rejestr narzędzi."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any

from sqlalchemy import update

from nexus_agent.db import (
    Setting,
    ToolCall,
    utcnow,
)
from nexus_agent.engine import accounts
from nexus_agent.engine.cli_constants import (
    AGENT_STATUS,
    AGENT_TOOLS,
    BACKGROUND_AGENT_MARKER,
    HIDDEN_TOOLS,
    MCP_PREFIX,
    RATE_LIMIT_KEY,
)
from nexus_agent.engine.run_files import tool_display_name
from nexus_agent.engine.run_follow_ups import FollowUpDelivery
from nexus_agent.engine.run_state import RunState, ToolCallState
from nexus_agent.engine.run_usage import (
    content_text,
    remember_usage,
    renewal,
    status_text,
)
from nexus_agent.engine.stream_parser import (
    agent_output,
    builtin_summary,
    denial_data,
    input_preview,
    parse_tool_result,
    rate_limit_warning,
    result_text,
    strip_images,
    truncate_content,
)

logger = logging.getLogger(__name__)


class StreamHandling(FollowUpDelivery):
    """Tłumaczenie strumienia zdarzeń CLI na zdarzenia interfejsu, historię i rejestr narzędzi."""

    async def _consume(self, process: asyncio.subprocess.Process, state: RunState) -> None:
        assert process.stdout is not None
        while True:
            line = await process.stdout.readline()
            if not line:
                return
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                logger.debug("Pominięto wiersz spoza JSON: %s", line[:200])
                continue
            if isinstance(event, dict):
                await self.handle_event(state, event)

    async def handle_event(self, state: RunState, event: dict[str, Any]) -> None:
        """Tłumaczy jedno zdarzenie strumienia CLI (także zdarzenia podagentów)."""
        kind = event.get("type")
        parent = event.get("parent_tool_use_id") or None
        state.last_event = time.monotonic()
        if kind == "user" and event.get("isReplay"):
            # Zdarzenie jest echem wiadomości z wejścia (``--replay-user-messages``), a nie wynikiem
            # narzędzia.
            await self._echo(state, event.get("message") or {})
            return
        if kind in ("assistant", "stream_event"):
            state.after_result = False
        if kind == "system":
            await self._system(state, event)
        elif kind == "stream_event":
            # Fragmenty odpowiedzi strumieniuje tylko agent główny; podagenci przysyłają całe bloki.
            if parent is None:
                await self._stream_event(state, event.get("event") or {})
        elif kind == "assistant":
            if parent is None:
                remember_usage(state, event.get("message") or {})
            await self._assistant(state, event.get("message") or {}, parent)
        elif kind == "user":
            await self._tool_results(state, event.get("message") or {}, parent)
        elif kind == "result" and parent is None:
            state.results.append(event)
            state.turn_usage.clear()
            state.result = event
            if state.interruption:
                # Wynik tury przerwanej przez Nexusa (``_przerwij``): to nie jest koniec pracy
                # agenta.
                return
            state.after_result = True
            await self._after_result(state)
        elif kind == "rate_limit_event":
            await self._rate_limit(state, event.get("rate_limit_info") or {})

    async def _system(self, state: RunState, event: dict[str, Any]) -> None:
        subtype = event.get("subtype")
        if subtype == "background_tasks_changed":
            state.background = bool(event.get("tasks"))
            return
        if subtype == "init":
            # Po zakończeniu podagentów w tle CLI rozpoczyna kolejną turę z nowym „init”.
            state.after_result = False
            state.session_id = event.get("session_id", "") or state.session_id
            state.model = event.get("model", "") or state.model
            if state.init_seen:
                return
            state.init_seen = True
            failed = [
                server.get("name")
                for server in event.get("mcp_servers") or []
                if isinstance(server, dict) and server.get("status") not in ("connected", None)
            ]
            if failed:
                await self.emit(
                    state.run_id,
                    "notice",
                    {"text": "Narzędzia serwera są niedostępne (błąd serwera MCP)."},
                )
        elif subtype == "task_notification":
            tool_use_id = str(event.get("tool_use_id") or "")
            call = state.calls.get(tool_use_id)
            if call is None or not call.agent:
                return
            status = AGENT_STATUS.get(str(event.get("status") or "").lower(), "done")
            summary = agent_output(str(event.get("summary") or ""))
            await self._finish_call(state, tool_use_id, status, summary or status_text(status), [])
        elif subtype == "task_progress":
            tool_use_id = str(event.get("tool_use_id") or "")
            call = state.calls.get(tool_use_id)
            if call is None or not call.agent:
                return
            text = str(event.get("description") or event.get("last_tool_name") or "")
            if text:
                await self.emit(
                    state.run_id, "tool.progress", {"tool_use_id": tool_use_id, "text": text[:300]}
                )

    async def _stream_event(self, state: RunState, event: dict[str, Any]) -> None:
        kind = event.get("type")
        if kind == "content_block_delta":
            delta = event.get("delta") or {}
            if delta.get("type") == "text_delta":
                state.text.parts.append(delta.get("text", ""))
                await self._flush(state.run_id, state.text)
            elif delta.get("type") == "thinking_delta":
                state.thinking.parts.append(delta.get("thinking", ""))
                await self._flush(state.run_id, state.thinking)
        elif kind == "content_block_start":
            await self._flush_all(state)
            block = event.get("content_block") or {}
            name = block.get("name", "")
            if block.get("type") == "tool_use" and name not in HIDDEN_TOOLS:
                await self.emit(state.run_id, "tool.pending", {"name": tool_display_name(name)})
            elif block.get("type") == "text":
                await self.emit(state.run_id, "text.block", {})
        elif kind == "message_stop":
            await self._flush_all(state)

    async def _assistant(
        self, state: RunState, message: dict[str, Any], parent: str | None
    ) -> None:
        if parent is None:
            await self._flush_all(state)
        content = []
        for block in message.get("content") or []:
            if not isinstance(block, dict):
                continue
            kind = block.get("type")
            if kind == "tool_use":
                name = block.get("name", "")
                if name in HIDDEN_TOOLS:
                    continue
                await self._start_call(state, block, parent)
                block = {**block, "name": tool_display_name(name)}
            elif kind == "text" and parent is not None:
                if block.get("text"):
                    data = {"parent_tool_use_id": parent}
                    await self.emit(state.run_id, "text.block", data)
                    await self.emit(state.run_id, "text.delta", {**data, "text": block["text"]})
                continue
            if kind in ("text", "thinking", "tool_use"):
                content.append(block)
        if parent is not None:
            return
        if message.get("model") == "<synthetic>" and accounts.error_kind(content_text(content)):
            # Komunikat CLI o limicie albo logowaniu konta silnika: sprawa operatora, nie rozmowy.
            # Przebieg przechodzi na inne konto albo kończy się błędem z ``friendly_error``.
            return
        if message.get("model") == "<synthetic>" and state.confirmation:
            # Wynik lokalnego polecenia CLI (na przykład /compact) po angielsku — klient dostaje
            # komunikat
            # Nexusa.
            content = [{"type": "text", "text": state.confirmation}]
            await self.emit(state.run_id, "text.block", {})
            await self.emit(state.run_id, "text.delta", {"text": state.confirmation})
            state.confirmation = ""
        if message.get("model"):
            state.model = message["model"]
        if content:
            await self._append(
                state, "assistant", "assistant", content, {"model": message.get("model", "")}
            )

    async def _start_call(self, state: RunState, block: dict[str, Any], parent: str | None) -> None:
        tool_use_id = block.get("id", "")
        raw_name = block.get("name", "")
        name = tool_display_name(raw_name)
        raw_input = block.get("input") if isinstance(block.get("input"), dict) else {}
        agent = raw_name in AGENT_TOOLS
        async with self._db.session() as session:
            call = ToolCall(
                run_id=state.run_id, tool_use_id=tool_use_id, name=name, input=raw_input
            )
            session.add(call)
            await session.flush()
            state.calls[tool_use_id] = ToolCallState(
                call.id,
                name,
                time.monotonic(),
                parent=parent,
                mcp=raw_name.startswith(MCP_PREFIX),
                agent=agent,
            )
        data: dict[str, Any] = {
            "tool_use_id": tool_use_id,
            "name": name,
            "input": input_preview(raw_input),
        }
        if parent is not None:
            data["parent_tool_use_id"] = parent
        if agent:
            data["agent"] = {
                "description": str(raw_input.get("description") or "")[:200],
                "subagent_type": str(raw_input.get("subagent_type") or ""),
                "background": bool(raw_input.get("run_in_background")),
            }
        await self.emit(state.run_id, "tool.started", data)

    async def _tool_results(
        self, state: RunState, message: dict[str, Any], parent: str | None
    ) -> None:
        content = message.get("content")
        if not isinstance(content, list):
            return
        stored = []
        for block in content:
            if not isinstance(block, dict) or block.get("type") != "tool_result":
                continue
            tool_use_id = block.get("tool_use_id", "")
            call = state.calls.get(tool_use_id)
            if call is None:
                continue
            status = "error" if block.get("is_error") else "done"
            files: list[dict[str, Any]] = []
            data: dict[str, str] | None = None
            if call.agent:
                text = result_text(block)
                if not block.get("is_error") and BACKGROUND_AGENT_MARKER in text.lower():
                    # Podagent w tle: wynik przyjdzie w zdarzeniu task_notification.
                    call.background = True
                    await self.emit(
                        state.run_id,
                        "tool.progress",
                        {"tool_use_id": tool_use_id, "text": "Pracuje w tle…"},
                    )
                    stored.append({**block, "content": truncate_content(block.get("content"))})
                    continue
                summary = agent_output(text) or status_text(status)
            elif call.mcp:
                summary, files = parse_tool_result(block)
                data = None if block.get("is_error") else denial_data(block)
            else:
                summary = builtin_summary(call.name, block)
            await self._finish_call(state, tool_use_id, status, summary, files, data)
            if call.mcp:
                stored.append({**block, "content": strip_images(block.get("content"))})
            else:
                stored.append({**block, "content": truncate_content(block.get("content"))})
        if stored and parent is None:
            await self._append(state, "user", "tool_results", stored, {})

    async def _finish_call(
        self,
        state: RunState,
        tool_use_id: str,
        status: str,
        summary: str,
        files: list[dict[str, Any]],
        extra_data: dict[str, str] | None = None,
    ) -> None:
        call = state.calls.pop(tool_use_id)
        duration = int((time.monotonic() - call.started) * 1000)
        if call.agent:
            # Podagent oddaje pliki wszystkich swoich wywołań (widoczne też w historii rozmowy).
            files = [*files, *call.files]
        async with self._db.session() as session:
            await session.execute(
                update(ToolCall)
                .where(ToolCall.id == call.call_id)
                .values(
                    status=status,
                    summary=summary[:2000],
                    duration_ms=duration,
                    output_file_ids=[f["id"] for f in files],
                )
            )
        if files:
            ancestor = state.calls.get(call.parent) if call.parent else None
            if ancestor is not None and ancestor.agent:
                ancestor.files.extend(files)
        data: dict[str, Any] = {
            "tool_use_id": tool_use_id,
            "name": call.name,
            "status": status,
            "summary": summary[:500],
            "files": files,
            "duration_ms": duration,
        }
        if extra_data:
            data["data"] = extra_data
        if call.parent is not None:
            data["parent_tool_use_id"] = call.parent
        await self.emit(state.run_id, "tool.finished", data)

    async def _close_open_calls(self, state: RunState, status: str) -> None:
        """Wywołania bez wyniku (przerwany przebieg) oznacza jako anulowane lub błędne."""
        final = "cancelled" if status == "cancelled" else "error"
        summary = "Anulowano" if final == "cancelled" else "Przerwano"
        # Najpierw najgłębiej zagnieżdżone (odwrotna kolejność), żeby pliki trafiły do podagentów.
        for tool_use_id in reversed(list(state.calls)):
            if tool_use_id in state.calls:
                await self._finish_call(state, tool_use_id, final, summary, [])

    async def _rate_limit(self, state: RunState, info: dict[str, Any]) -> None:
        """Zapamiętuje stan limitów konta (moduł Agenci) i ostrzega przy ich wyczerpywaniu."""
        if not isinstance(info, dict) or not info:
            return
        payload = json.dumps({**info, "updated_at": utcnow().isoformat()}, ensure_ascii=False)
        try:
            async with self._db.session() as session:
                await session.merge(Setting(key=RATE_LIMIT_KEY, value=payload, updated_at=utcnow()))

        except Exception:
            logger.debug("Nie zapisano stanu limitów konta", exc_info=True)
        # Stan limitów kont silnika zostaje po stronie operatora: w ustawieniach i w dzienniku.
        # Użytkownik nie może się z aplikacji dowiedzieć, z jakiego konta korzysta ani ile
        # zostało jego limitu — widzi wyłącznie własne saldo kredytów.
        if state.claude_account and not str(info.get("status") or "allowed").startswith("allowed"):
            # Konto odmówiło: odpoczywa do odnowienia limitu, a kolejne przebiegi biorą inne.
            accounts.move_away(
                self._settings.claude_profile_dir,
                state.claude_account,
                accounts.LIMIT,
                renewal(info),
            )
        warning = rate_limit_warning(info)
        if warning and not state.limit_warned:
            state.limit_warned = True
            logger.warning("Limity konta silnika (przebieg %s): %s", state.run_id, warning)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
