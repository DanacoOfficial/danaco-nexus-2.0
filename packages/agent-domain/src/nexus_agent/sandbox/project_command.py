# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/project_command.py
# Responsibility:   Implements project_command.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Polecenie w piaskownicy dla katalogu projektu: klon repozytorium, terminal, polecenia budowy."""

from __future__ import annotations

from pathlib import Path

from nexus_agent.config import Settings
from nexus_agent.engine.code_workspaces import project_key
from nexus_agent.sandbox import (
    bwrap,
    bwrap_constants,
    bwrap_runtime,
    sandbox_environment,
)
from nexus_agent.sandbox.network_proxy import Join
from nexus_agent.sandbox.policy import host_network_enabled


def project_sandbox_command(
    settings: Settings, directory: Path, parts: list[str], extra_env: dict[str, str] | None = None
) -> tuple[list[str], dict[str, str], Join | None]:
    """Polecenie, środowisko procesu i łącze sieci: ta sama piaskownica, w której pracuje agent.

    Widoczne są projekt, łańcuch narzędzi i katalog domowy zadania, nie widać kodu serwera ani
    cudzych
    projektów. Sieci hosta nie ma: ``npm install`` czy ``git clone`` idą przez pośrednika. Łącze
    (``None`` przy sieci hosta) otwiera i zamyka wywołujący. Środowisko budowane jest od zera —
    adres bazy i ścieżki sekretów procesu API nie trafiają do polecenia.
    """
    home = settings.work_dir / f"project-{project_key(settings, directory)}"
    home.mkdir(parents=True, exist_ok=True)
    env = {
        **sandbox_environment.program_environment(home),
        **sandbox_environment.base_environment(home=str(home)),
        **(extra_env or {}),
    }
    link = None if host_network_enabled(settings) else Join()
    try:
        command = bwrap.command(
            bwrap_runtime.find_bwrap(),
            parts,
            cwd=directory,
            write=(directory, home),
            read=(bwrap_constants.SERVER_MEMORY,),
            process_environment=env,
            network=link is None,
            proxy=link,
        )
    except BaseException:
        if link is not None:
            link.close()
        raise
    return command, env, link

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
