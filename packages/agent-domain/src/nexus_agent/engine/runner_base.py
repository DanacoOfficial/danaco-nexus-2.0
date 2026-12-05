# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/runner_base.py
# Responsibility:   Implements runner_base.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wspólna infrastruktura przebiegu: zdarzenia, zapis wiadomości, wejście CLI i koszt."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import time
import uuid
from typing import Any

from sqlalchemy import select

from nexus_agent.account_services import AccountServices, default_account_services
from nexus_agent.config import Settings
from nexus_agent.db import (
    Database,
    Message,
    RunEvent,
    ToolCall,
)
from nexus_agent.engine import commands
from nexus_agent.engine.cli_constants import TEXT_FLUSH_SECONDS
from nexus_agent.engine.command_responses import local_response
from nexus_agent.engine.run_state import RunState, StreamBuffer
from nexus_agent.engine.run_usage import run_usage
from nexus_agent.events import EventBus

logger = logging.getLogger(__name__)


class RunnerBase:
    """Wspólna infrastruktura przebiegu: zdarzenia, zapis wiadomości, wejście CLI i koszt."""

    def __init__(
        self,
        settings: Settings,
        database: Database,
        events: EventBus | None = None,
        services: AccountServices | None = None,
    ) -> None:
        self._settings = settings
        self._db = database
        self._services = services or default_account_services(settings)
        self._events = events or EventBus(settings.redis_url)
        self._shutdown = asyncio.Event()
        # Koszt trwających przebiegów na konto rozliczeniowe: saldo schodzi dopiero po
        # przebiegu, więc strażnik każdego z nich musi widzieć, co zużywają pozostałe.
        self._in_progress: dict[uuid.UUID, dict[uuid.UUID, int]] = {}

    def interrupt_all(self) -> None:
        """Przerywa wszystkie trwające przebiegi (zatrzymanie procesu roboczego)."""
        self._shutdown.set()

    async def emit(self, run_id: uuid.UUID, event_type: str, data: dict[str, Any]) -> None:
        """Zapisuje zdarzenie przebiegu (odczytywane strumieniowo przez API)."""
        async with self._db.session() as session:
            session.add(RunEvent(run_id=run_id, type=event_type, data=data))
        await self._events.notify(run_id)

    async def _flush(self, run_id: uuid.UUID, buffer: StreamBuffer, force: bool = False) -> None:
        if not buffer.parts:
            return
        if force or time.monotonic() - buffer.last_flush >= TEXT_FLUSH_SECONDS:
            text = "".join(buffer.parts)
            buffer.parts.clear()
            buffer.last_flush = time.monotonic()
            await self.emit(run_id, buffer.kind, {"text": text})

    async def _flush_all(self, state: RunState) -> None:
        await self._flush(state.run_id, state.text, force=True)
        await self._flush(state.run_id, state.thinking, force=True)

    async def _append(
        self,
        state: RunState,
        role: str,
        kind: str,
        content: list[dict[str, Any]],
        meta: dict[str, Any],
    ) -> None:
        async with self._db.session() as session:
            session.add(
                Message(
                    conversation_id=state.conversation_id,
                    run_id=state.run_id,
                    role=role,
                    kind=kind,
                    content=content,
                    meta=meta,
                )
            )

    async def _response_on_command(self, state: RunState, decision: commands.Decision) -> None:
        """Odpowiedź Nexusa na polecenie „/” bez udziału CLI: zdarzenia czatu i wpis w historii."""
        name = decision.command.name if decision.command is not None else decision.name
        if decision.local:
            text = await local_response(
                self._db,
                decision,
                state.conversation_id,
                state.owner_id,
                state.mode,
                self._services.credits,
                current=state.run_id,
            )
        else:
            text = decision.response
        command_state = (
            decision.command.command_state if decision.command is not None else "nieznane"
        )
        logger.info(
            "Przebieg %s: polecenie /%s (%s) — odpowiedź Nexusa, bez CLI",
            state.run_id,
            name,
            command_state,
        )
        await self.emit(state.run_id, "text.block", {})
        await self.emit(state.run_id, "text.delta", {"text": text})
        await self._append(
            state,
            "assistant",
            "assistant",
            [{"type": "text", "text": text}],
            {"polecenie": name, "stan": command_state},
        )

    async def _cost_so_far(self, state: RunState) -> int:
        """Funkcja zwraca koszt przebiegu liczony tak samo jak przy rozliczeniu, z bieżącą turą
        włącznie."""
        async with self._db.session() as session:
            tools = list(
                (
                    await session.scalars(
                        select(ToolCall.name).where(ToolCall.run_id == state.run_id)
                    )
                ).all()
            )
        return self._services.credits.run_cost(run_usage(state), tools)

    def _release_cost(self, state: RunState) -> None:
        """Usuwa przebieg z kosztów trwających: jego koszt jest już w saldzie albo przepadł."""
        if state.account is not None:
            self._in_progress.get(state.account, {}).pop(state.run_id, None)

    async def _write(self, state: RunState, text: str) -> bool:
        """Jedna wiadomość użytkownika na wejście CLI; ``False``, gdy wejścia już nie ma."""
        if state.input_ is None or state.closed_input:
            return False
        line = {
            "type": "user",
            "message": {"role": "user", "content": [{"type": "text", "text": text}]},
        }
        try:
            state.input_.write((json.dumps(line, ensure_ascii=False) + "\n").encode("utf-8"))
            await state.input_.drain()
        except (BrokenPipeError, ConnectionResetError):
            state.closed_input = True
            return False
        return True

    async def _close_input(self, state: RunState) -> None:
        if state.input_ is None or state.closed_input:
            return
        state.closed_input = True
        with contextlib.suppress(Exception):
            state.input_.close()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
