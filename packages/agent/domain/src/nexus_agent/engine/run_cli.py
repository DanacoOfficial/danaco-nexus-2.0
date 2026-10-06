"""Uruchomienie procesu CLI w przebiegu: przygotowanie, nadzór nad procesem i przejście między kontami."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import time
from collections import deque

from nexus_agent.db import (
    ADMIN_OWNER,
    Conversation,
)
from nexus_agent.engine import accounts
from nexus_agent.engine.cli_command import build_command, cli_in_sandbox, node_bin
from nexus_agent.engine.cli_constants import (
    ACCOUNT_SWITCH_PROMPT,
    MCP_SERVER_NAME,
    STDERR_TAIL_LINES,
    STREAM_LINE_LIMIT,
)
from nexus_agent.engine.cli_environment import cli_environment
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
from nexus_agent.engine.run_files import (
    copy_hooks,
    mcp_config,
    mcp_environment,
    prepare_files,
)
from nexus_agent.engine.run_state import RunState
from nexus_agent.engine.run_supervision import RunSupervision
from nexus_agent.engine.run_usage import (
    before_next_trial,
    collect_lines,
    conversation_account,
    error_text,
    remove_tree,
    terminate,
)
from nexus_agent.sandbox import bwrap, mcp_bridge, network_proxy
from nexus_agent.sandbox.policy import host_network_enabled, sandbox_active

logger = logging.getLogger(__name__)


class CliExecution(RunSupervision):
    """Uruchomienie procesu CLI w przebiegu: przygotowanie, nadzór nad procesem i przejście między kontami."""

    async def _run_cli_on_accounts(
        self,
        state: RunState,
        conversation: Conversation | None,
        prompt: str,
        options: RunOptions,
        limit_s: float,
    ) -> None:
        """``_run_cli`` z przeniesieniem na kolejne konto Claude po limicie albo błędzie logowania.

        Konto, które odmówiło, dostaje przerwę (``accounts.odsun``), a przebieg wznawia tę samą
        sesję CLI na następnym koncie. Gdy konta się skończą, zostaje błąd ostatniej próby.
        """
        profile = self._settings.claude_profile_dir
        end = time.monotonic() + limit_s
        prompt_after_change: str | None = None
        while True:
            remaining = end - time.monotonic()
            if remaining <= 0:
                raise RunTimedOut
            failure: CliFailure | None = None
            try:
                await self._run_cli(state, conversation, prompt, options, remaining, prompt_after_change)
                result = state.result or {}
                text = error_text(result) if result.get("is_error") else ""
            except JobError:
                raise
            except CliFailure as error:
                failure, text = error, str(error)
            kind = accounts.error_kind(text) if text else None
            if kind is None or not state.claude_account:
                if failure is not None:
                    raise failure
                return
            accounts.move_away(profile, state.claude_account, kind)
            next_ = accounts.choose(profile, skip=state.tried_account)
            if next_ is None or accounts.pause_until(profile, next_.name):
                logger.error(
                    "Przebieg %s: konto Claude %s — %s; brak innego dostępnego konta",
                    state.run_id,
                    state.claude_account,
                    kind,
                )
                if failure is not None:
                    raise failure
                return
            logger.warning(
                "Przebieg %s: konto Claude %s — %s; przechodzę na konto %s",
                state.run_id,
                state.claude_account,
                kind,
                next_.name,
            )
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
                prompt_after_change += "\n\nDopiski użytkownika z czasu pracy:\n\n" + "\n\n".join(overdue)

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
        # Bez piaskownicy konto klienta nie pracuje (tak jak terminal modułu Kod) — odmowa
        # przed sesją CLI i katalogiem zadania, więc nic po niej nie zostaje. Sprawność bwrap
        # jest zapamiętana w procesie, więc wybór ścieżki niżej daje ten sam wynik.
        if state.owner_id != ADMIN_OWNER and not sandbox_active(settings):
            raise MissingSandbox()
        if sandbox_active(settings):
            # Lista sekretów do zasłonięcia gotowa przed mostem MCP i katalogiem zadania: pierwsze
            # przeszukanie idzie w wątku, a przerwanie tutaj nie zostawia otwartych zasobów.
            await bwrap.prepare_secrets()
        session_id, resume, digest = await self._session_for(state, conversation)
        if resume and prompt_after_change:
            prompt = prompt_after_change
        account = accounts.choose(
            settings.claude_profile_dir,
            skip=state.tried_account,
            preferred=conversation_account(conversation),
        )
        state.claude_account = account.name if account else ""
        if account is not None:
            state.tried_account.add(account.name)
            await self._save_account(state, account.name)
        run_dir = settings.work_dir / f"cli-{state.run_id}"
        run_dir.mkdir(parents=True, exist_ok=True)
        cwd = options.workspace or settings.agent_dir
        cwd.mkdir(parents=True, exist_ok=True)
        config_path = run_dir / "mcp.json"
        hooks = copy_hooks(settings, run_dir)
        files = prepare_files(settings, options, run_dir, hooks)
        command = build_command(settings, config_path, session_id, resume, options=options, files=files)
        env = cli_environment(
            settings, run_dir, code=options.mode == "code", account=account, owner=state.owner_id
        )
        session_project = options.workspace if options.mode == "code" else None
        bridge: mcp_bridge.McpBridge | None = None
        join: network_proxy.Join | None = None
        pipe: int | None = None
        env_process = env
        if sandbox_active(settings):
            # Serwer MCP zostaje poza piaskownicą (potrzebuje kodu Nexusa i bazy), a CLI
            # dostaje do niego przelotkę przez gniazdo w katalogu zadania.
            bridge = mcp_bridge.McpBridge(
                run_dir,
                mcp_environment(
                    state.run_id,
                    state.conversation_id,
                    state.owner_id,
                    options.guest,
                    project=session_project,
                ),
            )
            await bridge.start()
            config_path.write_text(
                json.dumps(mcp_bridge.config_via_bridge(bridge, node_bin(settings), MCP_SERVER_NAME)),
                encoding="utf-8",
            )
            if not host_network_enabled(settings):
                # Bez sieci hosta: model i narzędzia sieciowe CLI (WebFetch, git i npm w trybie Kod)
                # idą przez pośrednika, a usługi na pętli zwrotnej serwera są poza zasięgiem.
                join = network_proxy.Join()
            try:
                command, env_process, pipe = cli_in_sandbox(
                    settings,
                    command,
                    env,
                    cwd=cwd,
                    run_dir=run_dir,
                    socket_directory=bridge.socket_directory,
                    join=join,
                    extra_write=(options.project_git,) if options.project_git else (),
                    extra_read=(hooks,),
                )
            except BaseException:
                if join is not None:
                    join.close()
                raise
        else:
            config_path.write_text(
                json.dumps(
                    mcp_config(
                        state.run_id,
                        state.conversation_id,
                        state.owner_id,
                        options.guest,
                        project=session_project,
                    )
                ),
                encoding="utf-8",
            )
        try:
            if join is not None:
                # Pośrednik słucha, zanim w piaskownicy ruszą przekaźnik i CLI. Start trwa
                # ułamek milisekundy i nie oddaje pętli, więc przerwanie nie zastanie go w połowie.
                join.open_()
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=cwd,
                env=env_process,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                limit=STREAM_LINE_LIMIT,
                start_new_session=True,
                pass_fds=(pipe,) if pipe is not None else (),
            )
        except BaseException:
            if join is not None:
                join.close()
            raise
        finally:
            # Potok ma już CLI; po stronie serwera koniec do odczytu nie jest potrzebny.
            if pipe is not None:
                os.close(pipe)
        stderr_tail: deque[str] = deque(maxlen=STDERR_TAIL_LINES)
        cancel = asyncio.Event()
        watcher = asyncio.create_task(self._watch_cancel(state.run_id, cancel))
        stderr_task = asyncio.create_task(collect_lines(process.stderr, stderr_tail))
        reader = asyncio.create_task(self._consume(process, state))
        cancel_wait = asyncio.create_task(cancel.wait())
        shutdown_wait = asyncio.create_task(self._shutdown.wait())
        stopping = asyncio.Event()
        guard = asyncio.create_task(self._guard(state, stopping))
        wait_stopping = asyncio.create_task(stopping.wait())
        provider: asyncio.Task[None] | None = None
        try:
            assert process.stdin is not None
            # Wejście zostaje otwarte: zamyka je dopiero wynik tury, po którym nic nie
            # trwa w tle i nic nie czeka (``_po_wyniku``) — inaczej dopisek nie miałby którędy
            # dojść, a CLI nie zacząłby tury po zakończeniu pracy w tle.
            state.input_ = process.stdin
            await self._write(state, digest + prompt)
            provider = asyncio.create_task(self._deliver_follow_ups(state))
            done, _ = await asyncio.wait(
                {reader, cancel_wait, shutdown_wait, wait_stopping},
                timeout=limit_s,
                return_when=asyncio.FIRST_COMPLETED,
            )
            if reader not in done:
                # Najpierw przerwanie tury (zapisana w sesji, wznawialna), dopiero potem sygnały.
                await self._interrupt(process, state, reader)
                reader.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await reader
                if cancel_wait in done:
                    raise RunCancelled
                if wait_stopping in done:
                    raise RunStopped(state.end_reason)
                raise RunInterrupted if shutdown_wait in done else RunTimedOut
            reader.result()
            returncode = await process.wait()
            await stderr_task
            await self._flush_all(state)
            if state.result is None:
                raise CliFailure(f"kod wyjścia {returncode}\n" + "\n".join(stderr_tail))
            if state.result.get("is_error"):
                state.result.setdefault("stderr", "\n".join(stderr_tail))
        finally:
            watcher.cancel()
            cancel_wait.cancel()
            shutdown_wait.cancel()
            guard.cancel()
            wait_stopping.cancel()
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
            await asyncio.gather(
                watcher,
                cancel_wait,
                shutdown_wait,
                guard,
                wait_stopping,
                stderr_task,
                return_exceptions=True,
            )
            if bridge is not None:
                await bridge.close()
            if join is not None:
                join.close()
            remove_tree(run_dir)
            remove_tree(hooks)
