# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/run_follow_ups.py
# Responsibility:   Implements run_follow_ups.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Dopiski użytkownika z czasu pracy: doręczanie na wejście CLI i potwierdzanie odbioru."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections import deque
from typing import Any

from sqlalchemy import select

from nexus_agent.db import (
    Message,
)
from nexus_agent.engine import commands, follow_ups
from nexus_agent.engine.cli_constants import FOLLOW_UPS_EVERY_S, SILENCE_AFTER_RESULT_S
from nexus_agent.engine.run_state import RunState
from nexus_agent.engine.run_usage import from_voice, messages_text
from nexus_agent.engine.runner_base import RunnerBase

logger = logging.getLogger(__name__)


class FollowUpDelivery(RunnerBase):
    """Dopiski użytkownika z czasu pracy: doręczanie na wejście CLI i potwierdzanie odbioru."""

    async def _follow_ups_pending(self, run_id: uuid.UUID) -> list[Message]:
        async with self._db.session() as session:
            messages = (
                await session.scalars(
                    select(Message)
                    .where(Message.run_id == run_id, Message.kind == "user")
                    .order_by(Message.id)
                )
            ).all()
        return [message for message in messages if follow_ups.state(message) == follow_ups.EXPECTS]

    async def _set_follow_up_state(self, message_id: int, state: str) -> None:
        async with self._db.session() as session:
            message = await session.get(Message, message_id)
            if message is not None and follow_ups.state(message) is not None:
                if follow_ups.forward(follow_ups.state(message), state):
                    message.meta = follow_ups.from_state(message.meta, state)

    async def _pass_follow_ups(self, state: RunState, messages: list[Message]) -> None:
        """Wpisuje dopiski na wejście CLI; agent dostanie je po bieżącym kroku."""
        for message in messages:
            decision = commands.recognize(messages_text(message), state.mode)
            if decision.to_cli is None:
                # Polecenie, na które odpowiada Nexus: agent nic nie dostaje, dopisek jest
                # obsłużony.
                await self._set_follow_up_state(message.id, follow_ups.PASSED)
                await self._set_follow_up_state(message.id, follow_ups.RECEIVED)
                await self.emit(state.run_id, "dopisek.odebrany", {"id": message.id})
                await self._response_on_command(state, decision)
                continue
            text = from_voice(message, decision.to_cli)
            # Stan przed zapisem na wejście: echo CLI może przyjść, zanim ten zapis by się skończył.
            await self._set_follow_up_state(message.id, follow_ups.PASSED)
            state.in_route.append((message.id, text))
            if not await self._write(state, text):
                state.in_route = deque(entry for entry in state.in_route if entry[0] != message.id)
                return

    async def _echo(self, state: RunState, message: dict[str, Any]) -> None:
        """Echo wiadomości z wejścia: pierwsza to treść zadania, kolejne to odebrane follow_ups.

        CLI oddaje echo każdej wiadomości osobno i w kolejności zapisu (sprawdzone dla dwóch
        dopisków w jednym kroku), więc wystarczy kolejka; treść rozstrzyga, gdyby kiedyś
        przestało to być prawdą.
        """
        state.after_result = False
        if not state.confirmed_prompt:
            state.confirmed_prompt = True
            return
        if not state.in_route:
            return
        content = message.get("content")
        text = (
            "\n".join(str(block.get("text", "")) for block in content if isinstance(block, dict))
            if isinstance(content, list)
            else str(content or "")
        )
        message_id = next(
            (id_ for id_, entered in state.in_route if entered == text), state.in_route[0][0]
        )
        state.in_route = deque(entry for entry in state.in_route if entry[0] != message_id)
        await self._set_follow_up_state(message_id, follow_ups.RECEIVED)
        await self.emit(state.run_id, "dopisek.odebrany", {"id": message_id})

    async def _after_result(self, state: RunState) -> None:
        """Koniec tury: wejście zostaje otwarte tylko wtedy, gdy praca jeszcze nie jest skończona.

        Zostaje, gdy w tle trwają zadania (CLI zacznie po nich nową turę), gdy agent nie
        odebrał jeszcze wpisanego dopisku albo gdy dopisek czeka w bazie — ten idzie od razu
        na wejście i otwiera kolejną turę. W pozostałych przypadkach zamknięte wejście kończy
        proces CLI.
        """
        if state.input_ is None or state.closed_input or state.background or state.in_route:
            return
        if state.interruption:
            # Wynik przerwanej tury: dopisków już nie dostarczamy, wejście zamyka ``_przerwij``.
            return
        async with state.input_lock:
            pending = await self._follow_ups_pending(state.run_id)
            if pending:
                await self._pass_follow_ups(state, pending)
                return
            await self._close_input(state)

    async def _deliver_follow_ups(self, state: RunState) -> None:
        """Pętla przebiegu: dopiski z bazy na wejście CLI i awaryjne zamknięcie wejścia."""
        while not state.closed_input:
            await asyncio.sleep(FOLLOW_UPS_EVERY_S)
            try:
                async with state.input_lock:
                    if state.closed_input:
                        return
                    pending = await self._follow_ups_pending(state.run_id)
                    if pending:
                        await self._pass_follow_ups(state, pending)
                        continue
                    if (
                        state.after_result
                        and not state.background
                        and time.monotonic() - state.last_event > SILENCE_AFTER_RESULT_S
                    ):
                        # Tura skończona, w tle nic nie trwa, a CLI od minuty milczy: sam już
                        # nie ruszy. Nieodebrane dopiski przejmie następne zadanie rozmowy.
                        logger.warning(
                            (
                                "Przebieg %s: CLI milczy po wyniku, zamykam wejście (dopisków w "
                                "drodze: %d)"
                            ),
                            state.run_id,
                            len(state.in_route),
                        )
                        await self._close_input(state)
                        return
            except Exception:
                logger.exception("Błąd doręczania dopisków w przebiegu %s", state.run_id)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
