# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/runner.py
# Responsibility:   Implements runner.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Przebieg agenta przez Claude Code CLI.

Każde zadanie uruchamia ``claude -p`` w trybie ``stream-json``. Narzędzia
Nexusa dostarcza serwer MCP (``nexus_agent.tools.server``) uruchamiany przez CLI
na czas zadania. Kontekst rozmowy utrzymuje sesja CLI: pierwsze zadanie
rozmowy tworzy ją (``--session-id``), kolejne wznawiają (``--resume``).

Tryb rozmowy (``Conversation.meta["mode"]``: ``chat``, ``research``, ``code``,
``site``) dokleja instrukcję z ``engine/modes/<tryb>.md``; tryb ``code``
dodaje narzędzia programistyczne CLI ograniczone do katalogu projektu.
Podagenci (narzędzie Agent) dziedziczą ograniczony zestaw narzędzi sesji;
ich zdarzenia (``parent_tool_use_id``) trafiają do interfejsu jako elementy
zagnieżdżone.

Strumień zdarzeń CLI jest tłumaczony na zdarzenia interfejsu (``RunEvent``),
wpisy historii (``Message``) i rejestr wywołań narzędzi (``ToolCall``).
Anulowanie przerywa turę żądaniem ``interrupt`` (tura zostaje w zapisie sesji), a potem kończy
całą grupę procesów CLI (razem z serwerem MCP i podagentami).
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_agent.db import (
    ADMIN_OWNER,
    Conversation,
    Message,
    Run,
)
from nexus_agent.engine import code_sessions, commands, follow_ups
from nexus_agent.engine.cli_constants import RESUME_PROMPT
from nexus_agent.engine.code_workspaces import (
    WorkspaceError,
    account_project,
)
from nexus_agent.engine.run_conclusion import RunConclusion
from nexus_agent.engine.run_errors import (
    CliFailure,
    JobError,
    MissingSandbox,
    RunCancelled,
    RunInterrupted,
    RunOptions,
    RunOutcome,
    RunStopped,
    RunTimedOut,
)
from nexus_agent.engine.run_files import conversation_mode, run_timeout_minutes
from nexus_agent.engine.run_state import RunJob, RunState
from nexus_agent.engine.run_usage import (
    from_voice,
    messages_text,
    prompt_text,
    result_error,
    seconds_from,
    time_in_words,
)
from nexus_agent.engine.stream_parser import friendly_error

logger = logging.getLogger(__name__)


class AgentRunner(RunConclusion):
    """Wykonuje przebiegi agenta przez Claude Code CLI."""

    async def execute(self, run_id: uuid.UUID) -> None:
        """Wykonuje przebieg do końca; stan końcowy zapisuje w bazie."""
        async with self._db.session() as session:
            run = await session.get(Run, run_id)
            if run is None:
                return
            conversation = await session.get(Conversation, run.conversation_id)
            messages = await self._prompt_messages(session, run_id)
        state = RunState(run_id, run.conversation_id)
        state.owner_id = conversation.owner_id if conversation else ADMIN_OWNER
        state.voice = bool(messages and (messages[0].meta or {}).get("voice"))
        meta = (conversation.meta if conversation else None) or {}
        mode = conversation_mode(meta)
        # Konto próbne może mieć krótszy limit czasu zadania (DANACO_NEXUS_2_GUEST_RUN_TIMEOUT_*).
        # Wynik „gość” liczy się raz na przebieg: limit czasu, podpowiedź systemowa i serwer MCP.
        guest = await self._services.credits.is_guest(state.owner_id)
        timeout = run_timeout_minutes(self._settings, mode, guest)
        job = RunJob(
            run=run,
            conversation=conversation,
            messages=messages,
            meta=meta,
            mode=mode,
            guest=guest,
            timeout_minutes=timeout,
            # Limit liczy się od pierwszego startu: powrót do kolejki po restarcie go nie odnawia.
            remaining_s=timeout * 60 - seconds_from(run.started_at),
        )
        await self.emit(run_id, "run.started", {"mode": mode} if mode != "chat" else {})
        outcome = await self._perform(job, state)
        await self._conclude(job, state, outcome)

    @staticmethod
    async def _prompt_messages(session: AsyncSession, run_id: uuid.UUID) -> list[Message]:
        """Treść zadania to wszystkie jego zwykłe wiadomości.

        W kolejce może ich przybyć kilka (dopisane, zanim ruszyło, albo przeniesione z poprzedniego
        zadania). Dopiski z czasu pracy idą osobno, na wejście CLI.
        """
        rows = await session.scalars(
            select(Message)
            .where(Message.run_id == run_id, Message.kind == "user")
            .order_by(Message.id)
        )
        return [message for message in rows.all() if follow_ups.state(message) is None]

    async def _perform(self, job: RunJob, state: RunState) -> RunOutcome:
        """Prowadzi przebieg i sprowadza każdy sposób jego zakończenia do ``RunOutcome``."""
        outcome = RunOutcome()
        try:
            await self._work(job, state, outcome)
            result = state.result or {}
            if result.get("is_error") or result.get("subtype", "success") != "success":
                outcome.status, outcome.error = "failed", result_error(result)
        except RunCancelled:
            outcome.status, outcome.error = "cancelled", "Zadanie anulowane."
        except RunTimedOut:
            outcome.status = "failed"
            outcome.error = (
                f"Zadanie przekroczyło limit czasu ({time_in_words(job.timeout_minutes * 60)})."
            )
        except RunInterrupted:
            if job.run.attempt < self._settings.run_resume_max:
                # Restart procesu roboczego (na przykład wydanie): przebieg wraca do kolejki i po
                # starcie
                # kontynuuje tę samą sesję CLI, zamiast przepaść w połowie pracy.
                outcome.status, outcome.resume = "queued", True
            else:
                outcome.status, outcome.error = (
                    "failed",
                    "Zadanie przerwane (restart procesu roboczego).",
                )
        except RunStopped as stopping:
            self._stopped(outcome, stopping.reason, state)
        except MissingSandbox as error:
            # Zadanie nie ruszyło: powód trafia do użytkownika wprost, a naliczać nie ma czego.
            outcome.status, outcome.error, outcome.denial = "failed", str(error), True
            logger.warning(
                "Przebieg %s: konto %s bez piaskownicy — agent odmówił pracy",
                state.run_id,
                state.owner_id,
            )
        except CliFailure as error:
            # Błąd zlecenia mówi użytkownikowi, co poprawić — zostaje bez zmian.
            outcome.status = "failed"
            outcome.error = (
                str(error) if isinstance(error, JobError) else friendly_error(str(error))
            )
            logger.error("Błąd CLI w przebiegu %s: %s", state.run_id, str(error)[-2000:])
        except Exception:
            # Treść wyjątku zostaje w dzienniku, nie na ekranie: bywa w niej ścieżka na
            # serwerze, fragment zapytania do bazy albo nazwa pliku producenta — rzeczy,
            # których użytkownik nie powinien widzieć i tak czy tak nic mu nie mówią.
            # Na ekran idzie zdanie, które da się przeczytać, i skrót identyfikatora
            # przebiegu, po którym da się znaleźć wpis w dzienniku.
            outcome.status = "failed"
            outcome.error = (
                "Coś poszło nie tak po naszej stronie — zadanie nie zostało wykonane. "
                f"Spróbuj jeszcze raz; jeśli wróci, podaj przy zgłoszeniu numer "
                f"{str(state.run_id)[:8]}."
            )
            logger.exception("Błąd przebiegu %s", state.run_id)
        return outcome

    async def _work(self, job: RunJob, state: RunState, outcome: RunOutcome) -> None:
        """Przygotowuje treść zadania i uruchamia CLI na dostępnych kontach."""
        if job.remaining_s <= 0:
            raise RunTimedOut
        options = self._options(job.mode, job.meta, state.voice, state.owner_id, job.guest)
        state.mode = job.mode
        if job.run.attempt:
            prompt = RESUME_PROMPT
        else:
            prompt = await self._content_for_cli(state, job.messages)
        # Wiadomość mogła być wyłącznie poleceniem, na które odpowiada Nexus — CLI nie startuje.
        outcome.without_cli = not prompt
        if prompt:
            await self._run_cli_on_accounts(
                state, job.conversation, prompt, options, job.remaining_s
            )
        if state.confirmation and not (state.result or {}).get("is_error"):
            await self._confirm_local_command(state)

    async def _confirm_local_command(self, state: RunState) -> None:
        """Polecenie lokalne CLI (na przykład /compact) skończyło się bez komunikatu — Nexus mówi,
        co
        zrobił."""
        await self.emit(state.run_id, "text.block", {})
        await self.emit(state.run_id, "text.delta", {"text": state.confirmation})
        await self._append(
            state, "assistant", "assistant", [{"type": "text", "text": state.confirmation}], {}
        )
        state.confirmation = ""

    def _stopped(self, outcome: RunOutcome, reason: str, state: RunState) -> None:
        """Metoda zatrzymuje przebieg przez strażnika: brak kredytów, pułap zadania albo bezczynność
        agenta."""
        settings = self._settings
        outcome.end_reason = reason
        if reason == "kredyty":
            outcome.status = "failed"
            outcome.error = (
                "Skończyły się kredyty – zadanie zatrzymane. Doładuj konto w ciągu "
                f"{settings.session_after_credits_h} h i napisz w tej rozmowie, "
                "a praca wznowi się z pełnym kontekstem."
            )
        elif reason == "pulap":
            outcome.status = "failed"
            outcome.error = (
                "Zadanie osiągnęło górną granicę pracy jednego zadania w Twoim planie i zostało "
                "zatrzymane. Napisz w tej rozmowie, co dalej — kolejne zadanie zacznie od "
                "miejsca, w którym przerwano."
            )
        elif state.after_result:
            # Odpowiedź była gotowa, w tle stały już tylko procesy — praca skończona.
            outcome.status, outcome.error = "done", ""
        else:
            outcome.status = "failed"
            outcome.error = (
                f"Agent nie pracował od {time_in_words(settings.run_idle_s)} – zadanie "
                "zatrzymane razem z procesami uruchomionymi w tle."
            )

    async def _content_for_cli(self, state: RunState, messages: list[Message]) -> str:
        """Treść zadania dla CLI po przejściu wiadomości przez listę poleceń „/” (``polecenia``).

        Polecenie zablokowane, nieznane albo zastąpione odpowiedzią Nexusa nie trafia do CLI —
        klient dostaje odpowiedź od razu. Pusty wynik: nic nie zostało dla agenta.
        """
        if not messages:
            prompt_text(None)
        texts: list[str] = []
        for message in messages:
            decision = commands.recognize(messages_text(message), state.mode)
            if decision.to_cli is None:
                await self._response_on_command(state, decision)
                continue
            if decision.command is not None:
                logger.info(
                    "Przebieg %s: polecenie /%s do CLI", state.run_id, decision.command.name
                )
                if not texts and decision.command.confirmation:
                    state.confirmation = decision.command.confirmation
            texts.append(from_voice(message, decision.to_cli))
        return "\n\n".join(texts)

    def _options(
        self, mode: str, meta: dict[str, Any], voice: bool, owner: uuid.UUID, guest: bool = False
    ) -> RunOptions:
        workspace = None
        if mode == "code":
            # Projekt musi należeć do konta rozmowy — API to sprawdza, ale tu agent dostaje
            # powłokę w katalogu projektu, więc kontrola stoi także w miejscu wykonania.
            name = str(meta.get("workspace") or "")
            try:
                workspace = account_project(self._settings, name, owner)
            except WorkspaceError as error:
                raise JobError(str(error)) from error
            if workspace is None:
                raise JobError(f"projekt „{name}” nie istnieje w module Kod")
            # Sesja z osobnym drzewem roboczym (7.6) pracuje w nim, nie w katalogu projektu –
            # dwie sesje w jednym projekcie nie dzielą wtedy katalogu roboczego.
            try:
                tree = code_sessions.tree_path(workspace, meta)
            except code_sessions.SessionError as error:
                raise JobError(str(error)) from error
            if tree is not None:
                return RunOptions(
                    mode=mode,
                    workspace=tree,
                    voice=voice,
                    project_git=workspace.resolve() / ".git",
                    guest=guest,
                )
        return RunOptions(mode=mode, workspace=workspace, voice=voice, guest=guest)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
