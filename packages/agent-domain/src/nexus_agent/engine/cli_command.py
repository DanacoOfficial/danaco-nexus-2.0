# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/cli_command.py
# Responsibility:   Implements cli_command.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Polecenie ``claude`` i jego uruchomienie w piaskownicy."""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from nexus_agent.config import Settings
from nexus_agent.engine.cli_constants import (
    AGENT_DENY,
    AGENT_TOOLS,
    ALLOWED_TOOLS,
    CODE_BASH_DENY,
    DISALLOWED_TOOLS,
    STREAM_FLAGS,
    WEB_TOOLS,
    WITHOUT_SETTINGS_FROM_FILE,
)
from nexus_agent.engine.cli_environment import (
    filter_cli_environment,
    pipe_token,
    run_effort,
)
from nexus_agent.engine.run_errors import RunOptions
from nexus_agent.engine.run_files import (
    RunFiles,
    prepare_files,
    session_tools,
)
from nexus_agent.sandbox import bwrap, bwrap_overlay, bwrap_runtime, network_proxy


def _profile_directories(settings: Settings, env: dict[str, str]) -> tuple[Path, Path, Path]:
    """Profil CLI, katalog konfiguracji konta i katalog sesji tego konta (tworzony, jeśli brak).

    Katalog konfiguracji konta leży w profilu (w środku pusty tmpfs); do zapisu wraca wyłącznie
    katalog sesji tego konta (CLAUDE_CODE_PROJECT_DIR_NAME) — cudzych rozmów w nim nie ma.
    """
    profile = settings.claude_profile_dir.resolve()
    config = Path(env.get("CLAUDE_CONFIG_DIR") or profile).resolve()
    if not config.is_relative_to(profile):
        # Katalog spoza profilu nie byłby przykryty tmpfs-em — wtedy zostaje sam profil.
        config = profile
    sessions = config / "projects" / (env.get("CLAUDE_CODE_PROJECT_DIR_NAME") or "nexus")
    sessions.mkdir(parents=True, exist_ok=True)
    return profile, config, sessions


def cli_in_sandbox(
    settings: Settings,
    command: list[str],
    env: dict[str, str],
    *,
    cwd: Path,
    run_dir: Path,
    socket_directory: Path,
    join: network_proxy.Join | None,
    extra_write: tuple[Path, ...] = (),
    extra_read: tuple[Path, ...] = (),
) -> tuple[list[str], dict[str, str], int | None]:
    """Polecenie CLI owinięte w piaskownicę, środowisko samego ``bwrap`` i potok z tokenem.

    Potok (``pass_fds``) zamyka wywołujący po starcie procesu. Środowisko ``bwrap`` jest puste,
    bo proces ``bwrap`` jest w piaskownicy procesem 1 i jego ``/proc/1/environ`` da się odczytać.
    """
    if command and command[0] == settings.claude_bin:
        # Dowiązanie (na przykład /danaco/uslugi/claude/bin/claude-uslugi) prowadzi do katalogu
        # wersji, a do
        # piaskownicy wchodzi tylko ten katalog (cli_directory) — w środku CLI startuje spod ścieżki
        # docelowej; inaczej polecenie kończy się kodem 127 (próba 2026-10-02).
        command = [str(cli_path(settings)), *command[1:]]
    profile, config, sessions = _profile_directories(settings, env)
    environment_inside, pipe = pipe_token(filter_cli_environment(env))
    # Ścieżka względna wskazywałaby w piaskownicy katalog projektu klienta, a nie tmpfs profilu.
    environment_inside["CLAUDE_CONFIG_DIR"] = str(config)
    environment_inside["CLAUDE_CODE_PROJECT_DIR_NAME"] = sessions.name
    try:
        # Blokada i wtyczka Gradle Fluttera do zapisu (``flutter build`` w trybie Kod) — w nowym
        # katalogu zadania, sprzątanym razem z ``run_dir``.
        sdk_directory = Path(tempfile.mkdtemp(prefix="sdk-", dir=run_dir))
        copies = bwrap_overlay.sdk_write(sdk_directory)
        environment_inside.update(bwrap_overlay.chrome_overlay(sdk_directory / "bin"))
        wrapped = bwrap.command(
            bwrap_runtime.find_bwrap(),
            command,
            cwd=cwd,
            # Do środka wchodzą wyłącznie zmienne, bez których CLI nie ruszy — konfiguracja
            # Nexusa (adres bazy, ścieżki do plików z kluczami) zostaje po tej stronie progu.
            process_environment=environment_inside,
            # Profil jest wspólny dla kont: token, cudze zapisy sesji, kopie edytowanych plików.
            # W środku to pusty tmpfs, a do zapisu wraca wyłącznie katalog sesji tego projektu.
            empty_dirs=(profile,),
            write=(cwd, sessions, run_dir, socket_directory, *extra_write),
            # Binarka CLI leży zwykle w łańcuchu narzędzi serwera, ale nie musi — bez jej
            # katalogu piaskownica nie miałaby czego uruchomić.
            # Katalog CLI (binarka) i kopia skryptów hooków przebiegu — tylko do odczytu.
            read=(cli_directory(settings), *extra_read),
            network=join is None,
            proxy=join,
            files=copies,
        )
    except BaseException:
        if pipe is not None:
            os.close(pipe)
        raise
    return wrapped, bwrap.bwrap_environment(), pipe


def cli_path(settings: Settings) -> Path:
    """Binarka Claude Code CLI po rozwiązaniu dowiązań (``DANACO_NEXUS_2_CLAUDE_BIN`` bywa
    dowiązaniem)."""
    return Path(shutil.which(settings.claude_bin) or settings.claude_bin).resolve()


def cli_directory(settings: Settings) -> Path:
    """Katalog z binarką Claude Code CLI (wpuszczany do piaskownicy do odczytu)."""
    return cli_path(settings).parent


def node_bin(settings: Settings) -> str:
    """Node uruchamiający przelotkę MCP w piaskownicy (obok binarki CLI albo z PATH)."""
    beside = (
        Path(shutil.which(settings.claude_bin) or settings.claude_bin).resolve().parent / "node"
    )
    if beside.exists():
        return str(beside)
    return shutil.which("node") or "node"


def _tool_rules(settings: Settings, options: RunOptions) -> tuple[list[str], list[str], list[str]]:
    """Funkcja zwraca narzędzia sesji oraz listy ``--allowed-tools`` i ``--disallowed-tools``."""
    tools = session_tools(settings, options)
    allowed = [
        *ALLOWED_TOOLS,
        *(tool for tool in tools if tool in ("Agent", "Workflow", *WEB_TOOLS)),
    ]
    enabled = set(tools) | (AGENT_TOOLS if "Agent" in tools else set())
    disallowed = [tool for tool in DISALLOWED_TOOLS if tool not in enabled]
    if "Agent" in tools:
        disallowed += AGENT_DENY
    if "Bash" in tools:
        # Polecenia Bash zatwierdza hook zgody z ustawień profilu kod (cli_profiles/hooks);
        # reguły niżej to pas bezpieczeństwa — granicą jest piaskownica Nexusa.
        disallowed += CODE_BASH_DENY
    return tools, allowed, disallowed


def build_command(
    settings: Settings,
    mcp_config_path: Path,
    session_id: str,
    resume: bool,
    voice: bool = False,
    options: RunOptions | None = None,
    files: RunFiles | None = None,
) -> list[str]:
    """Funkcja buduje polecenie ``claude -p`` (treść zadania przekazywana na stdin).

    Wszystko, co wiąże agenta, idzie mechanizmami CLI: instrukcja i fragment trybu w plikach,
    plik ``--settings`` profilu (``cli_profiles``), definicje podagentów, jawny tryb uprawnień
    i effort. Instrukcja jest budowana przy każdym żądaniu (``--system-prompt-snapshot off``),
    więc wznowiona rozmowa dostaje bieżącą treść. Brakujące pliki przebiegu zapisuje
    ``prepare_files`` obok ``mcp_config_path``.
    """
    options = options or RunOptions(voice=voice)
    if files is None:
        files = prepare_files(settings, options, mcp_config_path.parent)
    tools, allowed, disallowed = _tool_rules(settings, options)
    code = "Bash" in tools
    command = [
        settings.claude_bin,
        *STREAM_FLAGS,
        "--model",
        settings.claude_model,
        "--system-prompt-file",
        str(files.instructions),
        # Instrukcja z plików przy każdym żądaniu, także we wznowionej rozmowie (nowa instrukcja,
        # zasady, lista programów); niezmieniona treść trafia w cache jak dotąd.
        "--system-prompt-snapshot",
        "off",
        "--mcp-config",
        str(mcp_config_path),
        "--strict-mcp-config",
        *WITHOUT_SETTINGS_FROM_FILE,
        "--settings",
        str(files.settings),
        "--tools",
        ",".join(tools),
        "--allowed-tools",
        *allowed,
        "--disallowed-tools",
        *disallowed,
        # Tryb jawny w każdym przebiegu (także przy --resume): bez niego -p startuje w „auto”.
        "--permission-mode",
        "acceptEdits" if code else "dontAsk",
        # Bez hosta uprawnień: wszystko, co wymagałoby zgody, jest odrzucane.
        "--permission-prompts",
        "none",
    ]
    command += _optional_flags(settings, options, files)
    command += ["--resume", session_id] if resume else ["--session-id", session_id]
    return command


def _optional_flags(settings: Settings, options: RunOptions, files: RunFiles) -> list[str]:
    """Funkcja zwraca flagi zależne od konfiguracji i trybu: dopisek trybu, podagenci, model
    zapasowy, effort, limit tur."""
    command: list[str] = []
    if files.mode.is_file():
        command += ["--append-system-prompt-file", str(files.mode)]
    if settings.claude_subagents:
        command += ["--agents", str(files.agents), "--forward-subagent-text"]
        if files.subagent.is_file():
            command += ["--append-subagent-system-prompt-file", str(files.subagent)]
    if settings.claude_fallback_model and settings.claude_fallback_model != settings.claude_model:
        command += ["--fallback-model", settings.claude_fallback_model]
    effort = run_effort(settings, options)
    if effort:
        command += ["--effort", effort]
    if settings.claude_max_turns > 0:
        command += ["--max-turns", str(settings.claude_max_turns)]
    return command

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
