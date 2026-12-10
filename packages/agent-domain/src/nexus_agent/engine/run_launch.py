# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/run_launch.py
# Responsibility:   Implements run_launch.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Przygotowanie i start procesu CLI: katalog zadania, polecenie, piaskownica i most do
serwera MCP."""

from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from pathlib import Path

from nexus_agent.config import Settings
from nexus_agent.engine.accounts import Account
from nexus_agent.engine.cli_command import build_command, cli_in_sandbox, node_bin
from nexus_agent.engine.cli_constants import MCP_SERVER_NAME, STREAM_LINE_LIMIT
from nexus_agent.engine.cli_environment import (
    GATEWAY_VARIABLES,
    cli_environment,
    gateway_config,
)
from nexus_agent.engine.run_errors import RunOptions
from nexus_agent.engine.run_files import (
    copy_hooks,
    mcp_config,
    mcp_environment,
    prepare_files,
)
from nexus_agent.engine.run_state import RunState
from nexus_agent.engine.run_usage import remove_tree
from nexus_agent.sandbox import mcp_bridge, model_gateway, network_proxy
from nexus_agent.sandbox.policy import host_network_enabled, sandbox_active


@dataclass
class CliLaunch:
    """Wszystko, co potrzebne do startu procesu CLI i do posprzątania po nim."""

    command: list[str]
    environment: dict[str, str]
    cwd: Path
    run_dir: Path
    hooks: Path
    bridge: mcp_bridge.McpBridge | None = None
    join: network_proxy.Join | None = None
    gateway: model_gateway.ModelGateway | None = None
    pipe: int | None = None

    async def release(self) -> None:
        """Metoda zamyka proxy MCP, proxy sieci i relay bramy modeli, usuwa katalogi zadania."""
        if self.bridge is not None:
            await self.bridge.close()
        if self.join is not None:
            self.join.close()
        if self.gateway is not None:
            self.gateway.__exit__(None, None, None)
            self.gateway = None
        remove_tree(self.run_dir)
        remove_tree(self.hooks)


async def prepare_launch(
    settings: Settings,
    state: RunState,
    options: RunOptions,
    session_id: str,
    resume: bool,
    account: Account | None,
) -> CliLaunch:
    """Buduje polecenie CLI, a w piaskownicy także most do serwera MCP i pośrednika sieci."""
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
    launch = CliLaunch(command, env, cwd, run_dir, hooks)
    try:
        if sandbox_active(settings):
            await _wrap_in_sandbox(settings, state, options, launch, config_path)
        else:
            project = options.workspace if options.mode == "code" else None
            config = mcp_config(
                state.run_id, state.conversation_id, state.owner_id, options.guest, project=project
            )
            config_path.write_text(json.dumps(config), encoding="utf-8")
    except BaseException:
        await launch.release()
        raise
    return launch


async def _wrap_in_sandbox(
    settings: Settings, state: RunState, options: RunOptions, launch: CliLaunch, config_path: Path
) -> None:
    """Serwer MCP zostaje poza piaskownicą (potrzebuje kodu Nexusa i bazy), a CLI dostaje do niego
    przelotkę przez gniazdo w katalogu zadania."""
    project = options.workspace if options.mode == "code" else None
    launch.bridge = mcp_bridge.McpBridge(
        launch.run_dir,
        mcp_environment(
            state.run_id, state.conversation_id, state.owner_id, options.guest, project=project
        ),
    )
    await launch.bridge.start()
    config_path.write_text(
        json.dumps(
            mcp_bridge.config_via_bridge(launch.bridge, node_bin(settings), MCP_SERVER_NAME)
        ),
        encoding="utf-8",
    )
    gateway = (
        gateway_config(settings, state.owner_id)
        if model_gateway.configured(settings.model_gateway_url)
        else None
    )
    if gateway is not None:
        # Klucz bramy modeli zostaje poza sandboxem: proces CLI dostaje relay i token przebiegu.
        for name in GATEWAY_VARIABLES:
            launch.environment.pop(name, None)
    if not host_network_enabled(settings):
        # Bez sieci hosta: model i narzędzia sieciowe CLI (WebFetch, git i npm w trybie Kod)
        # idą przez pośrednika, a usługi na pętli zwrotnej serwera są poza zasięgiem.
        launch.join = network_proxy.Join(gateway=gateway)
    elif gateway is not None:
        # Z siecią hosta relay bramy słucha na losowym porcie pętli zwrotnej serwera.
        launch.gateway = model_gateway.ModelGateway(gateway).__enter__()
        launch.environment.update(launch.gateway.variables)
    launch.command, launch.environment, launch.pipe = cli_in_sandbox(
        settings,
        launch.command,
        launch.environment,
        cwd=launch.cwd,
        run_dir=launch.run_dir,
        socket_directory=launch.bridge.socket_directory,
        join=launch.join,
        extra_write=(options.project_git,) if options.project_git else (),
        extra_read=(launch.hooks,),
    )


async def spawn(launch: CliLaunch) -> asyncio.subprocess.Process:
    """Uruchamia proces CLI w osobnej grupie procesów; pośrednik sieci słucha, zanim ruszy CLI."""
    try:
        if launch.join is not None:
            # Start trwa ułamek milisekundy i nie oddaje pętli, więc przerwanie nie zastanie go w
            # połowie.
            launch.join.open_()
        return await asyncio.create_subprocess_exec(
            *launch.command,
            cwd=launch.cwd,
            env=launch.environment,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            limit=STREAM_LINE_LIMIT,
            start_new_session=True,
            pass_fds=(launch.pipe,) if launch.pipe is not None else (),
        )
    finally:
        # Potok ma już CLI; po stronie serwera koniec do odczytu nie jest potrzebny.
        if launch.pipe is not None:
            os.close(launch.pipe)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
