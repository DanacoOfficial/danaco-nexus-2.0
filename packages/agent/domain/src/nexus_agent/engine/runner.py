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

from sqlalchemy import select, update

from nexus_agent.db import (
    ADMIN_OWNER,
    Conversation,
    Message,
    Run,
    ToolCall,
    utcnow,
)
from nexus_agent.engine import code_sessions, commands, follow_ups, incognito
from nexus_agent.engine.cli_constants import RESUME_PROMPT
from nexus_agent.engine.code_workspaces import (
    WorkspaceError,
    account_project,
)
from nexus_agent.engine.run_cli import CliExecution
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
from nexus_agent.engine.run_files import conversation_mode, run_timeout_minutes
from nexus_agent.engine.run_state import RunState
from nexus_agent.engine.run_usage import (
    from_voice,
    messages_text,
    prompt_text,
    result_error,
    run_usage,
    seconds_from,
    time_in_words,
)
from nexus_agent.engine.stream_parser import friendly_error

logger = logging.getLogger(__name__)


class AgentRunner(CliExecution):
    """Wykonuje przebiegi agenta przez Claude Code CLI."""

    async def execute(self, run_id: uuid.UUID) -> None:
        """Wykonuje przebieg do końca; stan końcowy zapisuje w bazie."""
        async with self._db.session() as session:
            run = await session.get(Run, run_id)
            if run is None:
                return
            conversation = await session.get(Conversation, run.conversation_id)
            # Treść zadania to wszystkie jego zwykłe wiadomości: w kolejce może ich przybyć
            # kilka (dopisane, zanim ruszyło, albo przeniesione z poprzedniego zadania).
            # Dopiski z czasu pracy idą osobno, na wejście CLI.
            prompt_messages = [
                message
                for message in (
                    await session.scalars(
                        select(Message)
                        .where(Message.run_id == run_id, Message.kind == "user")
                        .order_by(Message.id)
                    )
                ).all()
                if follow_ups.state(message) is None
            ]
        prompt_message = prompt_messages[0] if prompt_messages else None
        state = RunState(run_id, run.conversation_id)
        state.owner_id = conversation.owner_id if conversation else ADMIN_OWNER
        state.voice = bool(prompt_message is not None and (prompt_message.meta or {}).get("voice"))
        meta = (conversation.meta if conversation else None) or {}
        mode = conversation_mode(meta)
        usage: dict[str, Any] = {}
        status, error_text = "done", ""
        end_reason = ""
        denial = False
        resume = False
        # Zadanie bez CLI (same polecenia „/”, na które odpowiada Nexus) nie kosztuje nic.
        without_cli = False
        # Konto próbne może mieć krótszy limit czasu zadania (NEXUS_GOSC_RUN_TIMEOUT_*).
        # Wynik „gość” liczy się raz na przebieg: limit czasu, podpowiedź systemowa i serwer MCP.
        guest = await self._services.credits.is_guest(state.owner_id)
        timeout = run_timeout_minutes(self._settings, mode, guest)
        # Limit liczy się od pierwszego startu: powrót do kolejki po restarcie go nie odnawia.
        remaining_s = timeout * 60 - seconds_from(run.started_at)
        await self.emit(run_id, "run.started", {"mode": mode} if mode != "chat" else {})
        try:
            if remaining_s <= 0:
                raise RunTimedOut
            options = self._options(mode, meta, state.voice, state.owner_id, guest)
            state.mode = mode
            if run.attempt:
                prompt = RESUME_PROMPT
            else:
                prompt = await self._content_for_cli(state, prompt_messages)
            # Wiadomość mogła być wyłącznie poleceniem, na które odpowiada Nexus — CLI nie startuje.
            without_cli = not prompt
            if prompt:
                await self._run_cli_on_accounts(state, conversation, prompt, options, remaining_s)
            result = state.result or {}
            if state.confirmation and not result.get("is_error"):
                # Polecenie lokalne CLI (np. /compact) skończyło się bez komunikatu — Nexus mówi, co zrobił.
                await self.emit(run_id, "text.block", {})
                await self.emit(run_id, "text.delta", {"text": state.confirmation})
                await self._append(
                    state, "assistant", "assistant", [{"type": "text", "text": state.confirmation}], {}
                )
                state.confirmation = ""
            if result.get("is_error") or result.get("subtype", "success") != "success":
                status = "failed"
                error_text = result_error(result)
        except RunCancelled:
            status, error_text = "cancelled", "Zadanie anulowane."
        except RunTimedOut:
            status = "failed"
            error_text = f"Zadanie przekroczyło limit czasu ({time_in_words(timeout * 60)})."
        except RunInterrupted:
            if run.attempt < self._settings.run_resume_max:
                # Restart procesu roboczego (np. wydanie): przebieg wraca do kolejki i po starcie
                # kontynuuje tę samą sesję CLI, zamiast przepaść w połowie pracy.
                resume = True
                status, error_text = "queued", ""
            else:
                status, error_text = "failed", "Zadanie przerwane (restart procesu roboczego)."
        except RunStopped as stopping:
            end_reason = stopping.reason
            if stopping.reason == "kredyty":
                status, error_text = (
                    "failed",
                    (
                        "Skończyły się kredyty – zadanie zatrzymane. Doładuj konto w ciągu "
                        f"{self._settings.session_after_credits_h} h i napisz w tej rozmowie, "
                        "a praca wznowi się z pełnym kontekstem."
                    ),
                )
            elif stopping.reason == "pulap":
                status, error_text = (
                    "failed",
                    (
                        "Zadanie osiągnęło górną granicę pracy jednego zadania w Twoim planie i zostało "
                        "zatrzymane. Napisz w tej rozmowie, co dalej — kolejne zadanie zacznie od "
                        "miejsca, w którym przerwano."
                    ),
                )
            elif state.after_result:
                # Odpowiedź była gotowa, w tle stały już tylko procesy — praca skończona.
                status, error_text = "done", ""
            else:
                status, error_text = (
                    "failed",
                    (
                        f"Agent nie pracował od {time_in_words(self._settings.run_idle_s)} – zadanie "
                        "zatrzymane razem z procesami uruchomionymi w tle."
                    ),
                )
        except MissingSandbox as error:
            # Zadanie nie ruszyło: powód trafia do użytkownika wprost, a naliczać nie ma czego.
            status, error_text, denial = "failed", str(error), True
            logger.warning(
                "Przebieg %s: konto %s bez piaskownicy — agent odmówił pracy", run_id, state.owner_id
            )
        except CliFailure as error:
            # Błąd zlecenia mówi użytkownikowi, co poprawić — zostaje bez zmian.
            status, error_text = (
                "failed",
                (str(error) if isinstance(error, JobError) else friendly_error(str(error))),
            )
            logger.error("Błąd CLI w przebiegu %s: %s", run_id, str(error)[-2000:])
        except Exception:  # noqa: BLE001 - błąd przebiegu raportowany w interfejsie
            # Treść wyjątku zostaje w dzienniku, nie na ekranie: bywa w niej ścieżka na
            # serwerze, fragment zapytania do bazy albo nazwa pliku producenta — rzeczy,
            # których użytkownik nie powinien widzieć i tak czy tak nic mu nie mówią.
            # Na ekran idzie zdanie, które da się przeczytać, i skrót identyfikatora
            # przebiegu, po którym da się znaleźć wpis w dzienniku.
            status = "failed"
            error_text = (
                "Coś poszło nie tak po naszej stronie — zadanie nie zostało wykonane. "
                f"Spróbuj jeszcze raz; jeśli wróci, podaj przy zgłoszeniu numer {str(run_id)[:8]}."
            )
            logger.exception("Błąd przebiegu %s", run_id)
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
        await self._close_open_calls(state, status)
        async with self._db.session() as session:
            # Ta sama blokada wiersza, którą bierze API, dopisując wiadomość do trwającej
            # pracy: dopisek zapisany w chwili kończenia trafia do przeniesienia albo — gdy
            # zadanie jest już zamknięte — API zakłada dla niego nowe zadanie.
            await session.scalar(select(Run.id).where(Run.id == run_id).with_for_update())
            values: dict[str, Any] = {
                "status": status,
                "error": error_text,
                "usage": usage,
                "finished_at": utcnow(),
                "end_reason": end_reason or None,
            }
            if resume:
                # Dopiski zostają przy przebiegu: wznowiony przebieg dostarczy je na wejście CLI.
                # `heartbeat_at` to tu chwila powrotu do kolejki (diagnostyka liczy od niej czekanie).
                values.update(finished_at=None, worker_id="", heartbeat_at=utcnow(), attempt=run.attempt + 1)
            await session.execute(update(Run).where(Run.id == run_id).values(**values))
            next_ = (
                None if resume else await follow_ups.move_unreceived(session, run_id, state.conversation_id)
            )
        if next_ is not None:
            logger.info("Przebieg %s: nieodebrane dopiski przechodzą do zadania %s", run_id, next_)
            await self._events.notify_queue()
        # Praca jest już wykonana, więc naliczamy ją także wtedy, gdy przebieg padł:
        # model i narzędzia zużyły czas maszyny niezależnie od wyniku. Anulowanie przez
        # użytkownika też kosztuje tyle, ile zdążyło policzyć. Odmowa bez piaskownicy nie
        # uruchomiła niczego, więc nie kosztuje nic.
        balance_after = None
        try:
            async with self._db.session() as session:
                used_tools = list(
                    (await session.scalars(select(ToolCall.name).where(ToolCall.run_id == run_id))).all()
                )
            cost = 0 if denial or without_cli else self._services.credits.run_cost(usage, used_tools)
            # Praca członka grupy schodzi z puli założyciela; poza grupą — z własnej.
            account = await self._services.credits.billing_account(state.owner_id)
            balance_after = await self._services.credits.charge(account, cost, run_id, usage)
        except Exception:  # noqa: BLE001 - brak naliczenia nie może przerwać zamknięcia przebiegu
            logger.exception("Nie udało się naliczyć kredytów za przebieg %s", run_id)
        finally:
            self._release_cost(state)
        if resume:
            # Bez zdarzenia końcowego i powiadomienia: praca trwa dalej po starcie procesu.
            logger.info(
                "Przebieg %s wraca do kolejki po restarcie procesu roboczego (wznowienie %d)",
                run_id,
                run.attempt + 1,
            )
            return
        final_type = {"done": "run.completed", "cancelled": "run.cancelled"}.get(status, "run.failed")
        await self.emit(
            run_id,
            final_type,
            {
                "error": error_text,
                "usage": usage,
                **({"saldo": balance_after} if balance_after is not None else {}),
            },
        )
        async with self._db.session() as session:
            conversation = await session.get(Conversation, run.conversation_id)
        # Powiadomienie push pokazuje tytuł na ekranie blokady — rozmowa incognito go nie ujawnia.
        title = incognito.title(conversation) if conversation is not None else ""
        await self._events.notify_finished(run_id, run.conversation_id, status, title)
        logger.info(
            "Przebieg %s (%s): %s | model: %s | tury: %s | tokeny wej.: %s (cache: %s) | wyj.: %s",
            run_id,
            mode,
            status,
            state.model or "-",
            usage.get("num_turns", "-"),
            usage.get("input_tokens", "-"),
            usage.get("cache_read_input_tokens", "-"),
            usage.get("output_tokens", "-"),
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
                logger.info("Przebieg %s: polecenie /%s do CLI", state.run_id, decision.command.name)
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
