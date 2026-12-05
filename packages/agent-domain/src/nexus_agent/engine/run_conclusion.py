# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/run_conclusion.py
# Responsibility:   Implements run_conclusion.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Zamknięcie przebiegu agenta: zapis stanu końcowego, rozliczenie kredytów i zdarzenia końcowe."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select, update

from nexus_agent.db import Conversation, Run, ToolCall, utcnow
from nexus_agent.engine import follow_ups, incognito
from nexus_agent.engine.run_cli import CliExecution
from nexus_agent.engine.run_errors import RunOutcome
from nexus_agent.engine.run_state import RunJob, RunState
from nexus_agent.engine.run_usage import run_usage

logger = logging.getLogger(__name__)


class RunConclusion(CliExecution):
    """Domyka przebieg po zakończeniu pracy CLI."""

    async def _conclude(self, job: RunJob, state: RunState, outcome: RunOutcome) -> None:
        """Zapisuje wynik, rozlicza pracę i oznajmia koniec; przebieg usunięty w trakcie pracy
        pomija."""
        run_id = state.run_id
        # Poza blokiem `try`: anulowany, przerwany albo ucięty limitem przebieg też płaci
        # za żetony, które zdążył zużyć, łącznie z niedokończoną turą.
        usage = run_usage(state)
        async with self._db.session() as session:
            exists = await session.scalar(select(Run.id).where(Run.id == run_id))
        if exists is None:
            # Przebieg usunięty w trakcie pracy: nie ma czego zamykać, zapisywać ani naliczać.
            logger.info("Przebieg %s usunięty w trakcie pracy — agent zatrzymany", run_id)
            self._release_cost(state)
            return
        await self._close_open_calls(state, outcome.status)
        await self._store_outcome(job, state, outcome, usage)
        balance_after = await self._charge(state, outcome, usage)
        if outcome.resume:
            # Bez zdarzenia końcowego i powiadomienia: praca trwa dalej po starcie procesu.
            logger.info(
                "Przebieg %s wraca do kolejki po restarcie procesu roboczego (wznowienie %d)",
                run_id,
                job.run.attempt + 1,
            )
            return
        await self._announce(job, state, outcome, usage, balance_after)

    async def _store_outcome(
        self, job: RunJob, state: RunState, outcome: RunOutcome, usage: dict[str, Any]
    ) -> None:
        run_id = state.run_id
        async with self._db.session() as session:
            # Ta sama blokada wiersza, którą bierze API, dopisując wiadomość do trwającej
            # pracy: dopisek zapisany w chwili kończenia trafia do przeniesienia albo — gdy
            # zadanie jest już zamknięte — API zakłada dla niego nowe zadanie.
            await session.scalar(select(Run.id).where(Run.id == run_id).with_for_update())
            values: dict[str, Any] = {
                "status": outcome.status,
                "error": outcome.error,
                "usage": usage,
                "finished_at": utcnow(),
                "end_reason": outcome.end_reason or None,
            }
            if outcome.resume:
                # Dopiski zostają przy przebiegu: wznowiony przebieg dostarczy je na wejście CLI.
                # `heartbeat_at` to tu chwila powrotu do kolejki (diagnostyka liczy od niej
                # czekanie).
                values.update(
                    finished_at=None,
                    worker_id="",
                    heartbeat_at=utcnow(),
                    attempt=job.run.attempt + 1,
                )
            await session.execute(update(Run).where(Run.id == run_id).values(**values))
            moved = (
                None
                if outcome.resume
                else await follow_ups.move_unreceived(session, run_id, state.conversation_id)
            )
        if moved is not None:
            logger.info("Przebieg %s: nieodebrane dopiski przechodzą do zadania %s", run_id, moved)
            await self._events.notify_queue()

    async def _charge(
        self, state: RunState, outcome: RunOutcome, usage: dict[str, Any]
    ) -> int | None:
        """Nalicza kredyty za wykonaną pracę i zwraca saldo po rozliczeniu.

        Praca jest już wykonana, więc naliczamy ją także wtedy, gdy przebieg padł: model i
        narzędzia zużyły czas maszyny niezależnie od wyniku. Anulowanie przez użytkownika też
        kosztuje tyle, ile zdążyło policzyć. Odmowa bez piaskownicy nie uruchomiła niczego, więc
        nie kosztuje nic.
        """
        balance_after = None
        try:
            async with self._db.session() as session:
                used_tools = list(
                    (
                        await session.scalars(
                            select(ToolCall.name).where(ToolCall.run_id == state.run_id)
                        )
                    ).all()
                )
            free = outcome.denial or outcome.without_cli
            cost = 0 if free else self._services.credits.run_cost(usage, used_tools)
            # Praca członka grupy schodzi z puli założyciela; poza grupą — z własnej.
            account = await self._services.credits.billing_account(state.owner_id)
            balance_after = await self._services.credits.charge(account, cost, state.run_id, usage)
        except Exception:
            logger.exception("Nie udało się naliczyć kredytów za przebieg %s", state.run_id)
        finally:
            self._release_cost(state)
        return balance_after

    async def _announce(
        self,
        job: RunJob,
        state: RunState,
        outcome: RunOutcome,
        usage: dict[str, Any],
        balance_after: int | None,
    ) -> None:
        """Funkcja wysyła zdarzenie końcowe i powiadomienie push o zakończeniu przebiegu."""
        run_id = state.run_id
        final_type = {"done": "run.completed", "cancelled": "run.cancelled"}.get(
            outcome.status, "run.failed"
        )
        await self.emit(
            run_id,
            final_type,
            {
                "error": outcome.error,
                "usage": usage,
                **({"balance": balance_after} if balance_after is not None else {}),
            },
        )
        async with self._db.session() as session:
            conversation = await session.get(Conversation, job.run.conversation_id)
        # Powiadomienie push pokazuje tytuł na ekranie blokady — rozmowa incognito go nie ujawnia.
        title = incognito.title(conversation) if conversation is not None else ""
        await self._events.notify_finished(run_id, job.run.conversation_id, outcome.status, title)
        logger.info(
            "Przebieg %s (%s): %s | model: %s | tury: %s | tokeny wej.: %s (cache: %s) | wyj.: %s",
            run_id,
            job.mode,
            outcome.status,
            state.model or "-",
            usage.get("num_turns", "-"),
            usage.get("input_tokens", "-"),
            usage.get("cache_read_input_tokens", "-"),
            usage.get("output_tokens", "-"),
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
