# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/run_supervision.py
# Responsibility:   Implements run_supervision.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Nadzór nad przebiegiem: sesja CLI, strażnik kredytów, anulowanie i przerwanie tury."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import time
import uuid

from sqlalchemy import select, update

from nexus_agent.db import (
    Conversation,
    Message,
    Run,
    utcnow,
)
from nexus_agent.engine.cli_constants import (
    CANCEL_POLL_SECONDS,
    HISTORY_DIGEST_CHARS,
    HISTORY_DIGEST_MESSAGES,
    INTERRUPTION_S,
)
from nexus_agent.engine.cli_sessions import move_sessions
from nexus_agent.engine.run_state import RunState
from nexus_agent.engine.run_stream import StreamHandling
from nexus_agent.engine.run_usage import CONVERSATION_ACCOUNT_KEY, terminate

logger = logging.getLogger(__name__)


class RunSupervision(StreamHandling):
    """Nadzór nad przebiegiem: sesja CLI, strażnik kredytów, anulowanie i przerwanie tury."""

    async def _save_account(self, state: RunState, name: str) -> None:
        """Zapamiętuje konto Claude rozmowy (``Conversation.meta["konto_claude"]``).

        Kolejna tura wraca na to samo konto, dopóki nie odpoczywa po limicie albo błędzie
        logowania: rozmowa nie skacze między kontami (każde przeniesienie to odczyt historii
        bez cache u nowego konta). Nazwa konta zostaje po stronie serwera — API jej nie oddaje.
        """
        async with self._db.session() as session:
            conversation = await session.get(
                Conversation, state.conversation_id, with_for_update=True
            )
            if (
                conversation is None
                or (conversation.meta or {}).get(CONVERSATION_ACCOUNT_KEY) == name
            ):
                return
            conversation.meta = {**(conversation.meta or {}), CONVERSATION_ACCOUNT_KEY: name}

    async def _session_for(
        self, state: RunState, conversation: Conversation | None
    ) -> tuple[str, bool, str]:
        """Identyfikator sesji CLI, czy wznawiać, oraz ewentualne streszczenie historii."""
        existing = conversation.claude_session_id if conversation else None
        # Zapis sesji ze starego układu (wspólny katalog kont) przechodzi do katalogu konta,
        # który jako jedyny jest widoczny w piaskownicy — rozmowa wznawia się bez utraty kontekstu.
        if existing and move_sessions(self._settings.claude_profile_dir, existing, state.owner_id):
            return existing, True, ""
        session_id = str(uuid.uuid4())
        digest = await self._history_digest(state) if existing else ""
        if existing:
            # Zapis sesji CLI zniknął: rozmowa dostaje streszczenie zamiast pełnego kontekstu.
            # Bez tego wpisu degradacja przechodzi bez śladu, bo nie jest błędem.
            logger.warning(
                (
                    "Przebieg %s: brak zapisu sesji CLI %s w %s — kontekst zastąpiony "
                    "streszczeniem (%s znaków)"
                ),
                state.run_id,
                existing,
                self._settings.claude_profile_dir,
                len(digest),
            )
            await self.emit(
                state.run_id,
                "notice",
                {
                    "text": (
                        "Zapis poprzedniej sesji wygasł — pracuję na streszczeniu "
                        "wcześniejszej rozmowy."
                    )
                },
            )
        async with self._db.session() as session:
            await session.execute(
                update(Conversation)
                .where(Conversation.id == state.conversation_id)
                .values(claude_session_id=session_id)
            )
        return session_id, False, digest

    async def _history_digest(self, state: RunState) -> str:
        """Streszczenie wcześniejszych tur, gdy zapis sesji CLI nie jest już dostępny."""
        async with self._db.session() as session:
            rows = (
                await session.scalars(
                    select(Message)
                    .where(
                        Message.conversation_id == state.conversation_id,
                        Message.run_id != state.run_id,
                        Message.kind.in_(("user", "assistant")),
                    )
                    .order_by(Message.id.desc())
                    .limit(HISTORY_DIGEST_MESSAGES)
                )
            ).all()
        lines = []
        for row in reversed(rows):
            text = " ".join(
                block.get("text", "")
                for block in row.content
                if isinstance(block, dict) and block.get("type") == "text"
            ).strip()
            if text:
                who = "Użytkownik" if row.kind == "user" else "Asystent"
                lines.append(f"{who}: {text[:HISTORY_DIGEST_CHARS]}")
        if not lines:
            return ""
        return (
            "[Wcześniejsza część tej rozmowy – streszczenie]\n"
            + "\n\n".join(lines)
            + "\n[Koniec streszczenia]\n\n"
        )

    async def _interrupt(
        self, process: asyncio.subprocess.Process, state: RunState, reader: asyncio.Task[None]
    ) -> None:
        """Kończy pracę CLI tak, żeby przerwana tura została w zapisie sesji.

        SIGTERM zostawia turę bez wyniku i bez zapisu tego, co agent zrobił od ostatniej wiadomości.
        Żądanie sterujące ``interrupt`` na wejściu ``stream-json`` kończy turę wynikiem
        ``error_during_execution`` (zapisana, wznawialna), a zamknięte potem wejście kończy proces.
        Gdy CLI nie odpowie w ``PRZERWANIE_S`` — SIGTERM, a po nim SIGKILL (``terminate``).
        """
        if process.returncode is None and state.input_ is not None and not state.closed_input:
            results = len(state.results)
            state.interruption = True
            task = {
                "type": "control_request",
                "request_id": f"przerwij-{uuid.uuid4().hex[:12]}",
                "request": {"subtype": "interrupt"},
            }
            try:
                state.input_.write((json.dumps(task) + "\n").encode("utf-8"))
                await state.input_.drain()
                deadline = time.monotonic() + INTERRUPTION_S
                while (
                    time.monotonic() < deadline
                    and len(state.results) == results
                    and not reader.done()
                ):
                    await asyncio.sleep(0.05)
                logger.info(
                    "Przebieg %s: tura przerwana żądaniem interrupt (%s)",
                    state.run_id,
                    "wynik zapisany" if len(state.results) > results else "bez wyniku w czasie",
                )
            except (BrokenPipeError, ConnectionResetError):
                pass
            await self._close_input(state)
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(process.wait(), INTERRUPTION_S)
        await terminate(process)

    async def _watch_cancel(self, run_id: uuid.UUID, cancel: asyncio.Event) -> None:
        while not cancel.is_set():
            await asyncio.sleep(CANCEL_POLL_SECONDS)
            async with self._db.session() as session:
                row = (
                    await session.execute(
                        select(Run.id, Run.cancel_requested).where(Run.id == run_id)
                    )
                ).first()
                await session.execute(
                    update(Run).where(Run.id == run_id).values(heartbeat_at=utcnow())
                )
            # Brak wiersza: przebieg zniknął z rozmową albo kontem. Wyniku nie ma komu oddać,
            # więc CLI kończy pracę, a z nim piaskownica ze wszystkim, co zostawił w tle.
            if row is None or row.cancel_requested:
                cancel.set()

    async def _guard(self, state: RunState, stopping: asyncio.Event) -> None:
        """Zatrzymuje przebieg, gdy konto nie ma już kredytów, zadanie przekroczyło pułap
        planu albo agent od dawna nic nie robi.

        Klient płaci za pracę, więc przebieg trwa, dopóki starcza kredytów. Saldo schodzi
        dopiero po przebiegu, dlatego od salda odejmowany jest koszt wszystkich trwających
        przebiegów tego samego konta rozliczeniowego (``_w_toku``). Pułap
        (``CreditAccounting.run_cap``) dotyczy jednego zadania i nie zależy od salda: duże saldo nie
        znika w jednym przebiegu.
        """
        state.account = await self._services.credits.billing_account(state.owner_id)
        state.cap = await self._services.credits.run_cap(state.owner_id)
        in_progress = self._in_progress.setdefault(state.account, {})
        while True:
            await asyncio.sleep(self._settings.run_check_s)
            if time.monotonic() - state.last_event > self._settings.run_idle_s:
                state.end_reason = "bezczynnosc"
                stopping.set()
                return
            in_progress[state.run_id] = await self._cost_so_far(state)
            if state.cap and in_progress[state.run_id] > state.cap:
                state.end_reason = "pulap"
                stopping.set()
                return
            balance = await self._services.credits.balance(state.account)
            # Koszt równy saldu jeszcze się w nim mieści; zatrzymuje dopiero jego przekroczenie.
            if balance - sum(in_progress.values()) < 0:
                state.end_reason = "kredyty"
                stopping.set()
                return

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
