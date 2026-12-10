# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/run_cli.py
# Responsibility:   Implements run_cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Uruchomienie procesu CLI w przebiegu: przygotowanie, nadzór nad procesem i przejście między
kontami."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from collections import deque
from typing import Any

from nexus_agent.db import (
    ADMIN_OWNER,
    Conversation,
)
from nexus_agent.engine import accounts
from nexus_agent.engine.accounts import Account
from nexus_agent.engine.cli_constants import (
    ACCOUNT_SWITCH_PROMPT,
    STDERR_TAIL_LINES,
)
from nexus_agent.engine.run_errors import (
    CliFailure,
    JobError,
    MissingSandbox,
    RunCancelled,
    RunInterrupted,
    RunOptions,
    RunStopped,
    RunTimedOut,
)
from nexus_agent.engine.run_launch import prepare_launch, spawn
from nexus_agent.engine.run_state import RunState
from nexus_agent.engine.run_supervision import RunSupervision
from nexus_agent.engine.run_usage import (
    before_next_trial,
    collect_lines,
    conversation_account,
    error_text,
    terminate,
)
from nexus_agent.sandbox import bwrap_secrets
from nexus_agent.sandbox.policy import sandbox_active

logger = logging.getLogger(__name__)


class CliExecution(RunSupervision):
    """Uruchomienie procesu CLI w przebiegu: przygotowanie, nadzór nad procesem i przejście między
    kontami."""

    async def _run_cli_on_accounts(
        self,
        state: RunState,
        conversation: Conversation | None,
        prompt: str,
        options: RunOptions,
        limit_s: float,
    ) -> None:
        """``_run_cli`` z przeniesieniem na kolejne konto Claude po limicie albo błędzie logowania.

        Konto, które odmówiło, dostaje przerwę (``accounts.move_away``), a przebieg wznawia tę samą
        sesję CLI na następnym koncie. Gdy konta się skończą, zostaje błąd ostatniej próby.
        """
        end = time.monotonic() + limit_s
        prompt_after_change: str | None = None
        while True:
            remaining = end - time.monotonic()
            if remaining <= 0:
                raise RunTimedOut
            failure: CliFailure | None = None
            try:
                await self._run_cli(
                    state, conversation, prompt, options, remaining, prompt_after_change
                )
                result = state.result or {}
                text = error_text(result) if result.get("is_error") else ""
            except JobError:
                raise
            except CliFailure as error:
                failure, text = error, str(error)
            kind = accounts.error_kind(text) if text else None
            next_account = (
                self._next_account(state, kind) if kind and state.claude_account else None
            )
            if next_account is None:
                if failure is not None:
                    raise failure
                return
            conversation, prompt_after_change = await self._prepare_switch(state, prompt)

    def _next_account(self, state: RunState, kind: str) -> accounts.Account | None:
        """Wyłącza konto, które odmówiło, i zwraca następne dostępne (``None`` — brak innego)."""
        profile = self._settings.claude_profile_dir
        accounts.move_away(profile, state.claude_account, kind)
        next_account = accounts.choose(profile, skip=state.tried_account)
        if next_account is None or accounts.pause_until(profile, next_account.name):
            logger.error(
                "Przebieg %s: konto Claude %s — %s; brak innego dostępnego konta",
                state.run_id,
                state.claude_account,
                kind,
            )
            return None
        logger.warning(
            "Przebieg %s: konto Claude %s — %s; przechodzę na konto %s",
            state.run_id,
            state.claude_account,
            kind,
            next_account.name,
        )
        return next_account

    async def _prepare_switch(
        self, state: RunState, prompt: str
    ) -> tuple[Conversation | None, str]:
        """Funkcja zwraca stan przebiegu przed próbą na nowym koncie: sesję z bazy i polecenie z
        zapowiedzią zmiany."""
        # Dopiski wpisane na wejście, których poprzedni proces nie odebrał, idą z poleceniem:
        # ich stan (przekazana) już się nie cofnie, więc nikt inny ich nie dostarczy.
        overdue = [text for _, text in state.in_route]
        # Narzędzia, których proces nie skończył, kończą się z nim; nowa próba ma własne.
        await self._close_open_calls(state, "failed")
        before_next_trial(state)
        async with self._db.session() as session:
            # Pierwsza próba mogła założyć sesję CLI — kolejna ma ją wznowić.
            conversation = await session.get(Conversation, state.conversation_id)
        prompt_after_change = ACCOUNT_SWITCH_PROMPT + prompt
        if overdue:
            prompt_after_change += "\n\nDopiski użytkownika z czasu pracy:\n\n" + "\n\n".join(
                overdue
            )
        return conversation, prompt_after_change

    async def _run_cli(
        self,
        state: RunState,
        conversation: Conversation | None,
        prompt: str,
        options: RunOptions,
        limit_s: float,
        prompt_after_change: str | None = None,
    ) -> None:
        settings = self._settings
        # Gdy sandbox jest włączony, a bwrap nie działa, żadne konto nie pracuje: awaria nie może
        # po cichu dać agentowi dysku serwera. Jawne ``sandbox_enabled=False`` (diagnostyka)
        # dopuszcza wyłącznie konto administratora instalacji. Odmowa pada przed sesją CLI
        # i katalogiem zadania, więc nic po niej nie zostaje. Sprawność bwrap jest zapamiętana
        # w procesie, więc wybór ścieżki niżej daje ten sam wynik.
        if not sandbox_active(settings) and (
            settings.sandbox_enabled or state.owner_id != ADMIN_OWNER
        ):
            raise MissingSandbox()
        if sandbox_active(settings):
            # Lista sekretów do zasłonięcia gotowa przed mostem MCP i katalogiem zadania: pierwsze
            # przeszukanie idzie w wątku, a przerwanie tutaj nie zostawia otwartych zasobów.
            await bwrap_secrets.prepare_secrets()
        session_id, resume, digest = await self._session_for(state, conversation)
        if resume and prompt_after_change:
            prompt = prompt_after_change
        account = await self._pick_account(state, conversation)
        launch = await prepare_launch(settings, state, options, session_id, resume, account)
        try:
            process = await spawn(launch)
            await self._supervise(process, state, digest + prompt, limit_s)
        finally:
            await launch.release()

    async def _pick_account(
        self, state: RunState, conversation: Conversation | None
    ) -> Account | None:
        """Wybiera konto Claude dla próby: preferowane z rozmowy, z pominięciem już
        wypróbowanych."""
        account = accounts.choose(
            self._settings.claude_profile_dir,
            skip=state.tried_account,
            preferred=conversation_account(conversation),
        )
        state.claude_account = account.name if account else ""
        if account is not None:
            state.tried_account.add(account.name)
            await self._save_account(state, account.name)
        return account

    async def _supervise(
        self, process: asyncio.subprocess.Process, state: RunState, text: str, limit_s: float
    ) -> None:
        """Czeka na koniec pracy CLI, pilnując anulowania, zatrzymania i limitu czasu."""
        stderr_tail: deque[str] = deque(maxlen=STDERR_TAIL_LINES)
        cancel = asyncio.Event()
        stopping = asyncio.Event()
        stderr_task = asyncio.create_task(collect_lines(process.stderr, stderr_tail))
        reader = asyncio.create_task(self._consume(process, state))
        helpers = {
            "watcher": asyncio.create_task(self._watch_cancel(state.run_id, cancel)),
            "cancel": asyncio.create_task(cancel.wait()),
            "shutdown": asyncio.create_task(self._shutdown.wait()),
            "guard": asyncio.create_task(self._guard(state, stopping)),
            "stopping": asyncio.create_task(stopping.wait()),
        }
        provider: asyncio.Task[None] | None = None
        try:
            assert process.stdin is not None
            # Wejście zostaje otwarte: zamyka je dopiero wynik tury, po którym nic nie
            # trwa w tle i nic nie czeka (``_after_result``) — inaczej dopisek nie miałby którędy
            # dojść, a CLI nie zacząłby tury po zakończeniu pracy w tle.
            state.input_ = process.stdin
            await self._write(state, text)
            provider = asyncio.create_task(self._deliver_follow_ups(state))
            done, _ = await asyncio.wait(
                {reader, helpers["cancel"], helpers["shutdown"], helpers["stopping"]},
                timeout=limit_s,
                return_when=asyncio.FIRST_COMPLETED,
            )
            if reader not in done:
                await self._abort(
                    process, state, reader, {name for name, task in helpers.items() if task in done}
                )
            reader.result()
            returncode = await process.wait()
            await stderr_task
            await self._flush_all(state)
            if state.result is None:
                raise CliFailure(f"kod wyjścia {returncode}\n" + "\n".join(stderr_tail))
            if state.result.get("is_error"):
                state.result.setdefault("stderr", "\n".join(stderr_tail))
        finally:
            await self._stop_helpers(process, state, [*helpers.values()], stderr_task, provider)

    async def _abort(
        self,
        process: asyncio.subprocess.Process,
        state: RunState,
        reader: asyncio.Task[None],
        reasons: set[str],
    ) -> None:
        """Kończy pracę przerwaną z zewnątrz i zgłasza powód wyjątkiem."""
        # Najpierw następuje przerwanie tury (zapisanej w sesji, wznawialnej), dopiero potem
        # wysyłane są sygnały.
        await self._interrupt(process, state, reader)
        reader.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await reader
        if "cancel" in reasons:
            raise RunCancelled
        if "stopping" in reasons:
            raise RunStopped(state.end_reason)
        raise RunInterrupted if "shutdown" in reasons else RunTimedOut

    @staticmethod
    async def _stop_helpers(
        process: asyncio.subprocess.Process,
        state: RunState,
        helpers: list[asyncio.Task[Any]],
        stderr_task: asyncio.Task[None],
        provider: asyncio.Task[None] | None,
    ) -> None:
        for task in helpers:
            task.cancel()
        state.closed_input = True
        if provider is not None:
            provider.cancel()
            await asyncio.gather(provider, return_exceptions=True)
        if process.returncode is None:
            await terminate(process)
        if not stderr_task.done():
            stderr_task.cancel()
        # `cancel()` samo niczego nie kończy — zaznacza tylko prośbę. Bez zebrania
        # zadań wychodzimy z biegu, zanim `_watch_cancel` domknie swoją sesję bazy,
        # i zostawiamy zadanie w trakcie wycofywania transakcji. W usłudze pętla
        # działa dalej i zdąży je posprzątać; w testach pętla zamyka się zaraz po
        # biegu i `asyncio.runners._cancel_all_tasks` potrafił na takim zadaniu
        # stanąć na zawsze — cała bramka wydania wisiała wtedy do limitu czasu.
        await asyncio.gather(*helpers, stderr_task, return_exceptions=True)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
