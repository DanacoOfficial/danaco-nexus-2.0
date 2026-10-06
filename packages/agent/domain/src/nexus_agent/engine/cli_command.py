"""Polecenie ``claude`` i jego uruchomienie w piaskownicy."""

from __future__ import annotations

import logging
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
from nexus_agent.sandbox import bwrap, network_proxy

logger = logging.getLogger(__name__)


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
    profile = settings.claude_profile_dir.resolve()
    if command and command[0] == settings.claude_bin:
        # Dowiązanie (np. /danaco/uslugi/claude/bin/claude-uslugi) prowadzi do katalogu wersji, a do
        # piaskownicy wchodzi tylko ten katalog (katalog_cli) — w środku CLI startuje spod ścieżki
        # docelowej; inaczej polecenie kończy się kodem 127 (próba 2026-10-02).
        command = [str(cli_path(settings)), *command[1:]]
    # Katalog konfiguracji konta leży w profilu (w środku pusty tmpfs); do zapisu wraca wyłącznie
    # katalog sesji tego konta (CLAUDE_CODE_PROJECT_DIR_NAME) — cudzych rozmów w nim nie ma.
    config = Path(env.get("CLAUDE_CONFIG_DIR") or profile).resolve()
    if not config.is_relative_to(profile):
        # Katalog spoza profilu nie byłby przykryty tmpfs-em — wtedy zostaje sam profil.
        config = profile
    sessions = config / "projects" / (env.get("CLAUDE_CODE_PROJECT_DIR_NAME") or "nexus")
    sessions.mkdir(parents=True, exist_ok=True)
    environment_inside, pipe = pipe_token(filter_cli_environment(env))
    # Ścieżka względna wskazywałaby w piaskownicy katalog projektu klienta, a nie tmpfs profilu.
    environment_inside["CLAUDE_CONFIG_DIR"] = str(config)
    environment_inside["CLAUDE_CODE_PROJECT_DIR_NAME"] = sessions.name
    try:
        # Blokada i wtyczka Gradle Fluttera do zapisu (``flutter build`` w trybie Kod) — w nowym
        # katalogu zadania, sprzątanym razem z ``run_dir``.
        sdk_directory = Path(tempfile.mkdtemp(prefix="sdk-", dir=run_dir))
        copies = bwrap.sdk_write(sdk_directory)
        environment_inside.update(bwrap.chrome_overlay(sdk_directory / "bin"))
        wrapped = bwrap.command(
            bwrap.find_bwrap(),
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
    """Binarka Claude Code CLI po rozwiązaniu dowiązań (``NEXUS_CLAUDE_BIN`` bywa dowiązaniem)."""
    return Path(shutil.which(settings.claude_bin) or settings.claude_bin).resolve()


def cli_directory(settings: Settings) -> Path:
    """Katalog z binarką Claude Code CLI (wpuszczany do piaskownicy do odczytu)."""
    return cli_path(settings).parent


def node_bin(settings: Settings) -> str:
    """Node uruchamiający przelotkę MCP w piaskownicy (obok binarki CLI albo z PATH)."""
    obok = Path(shutil.which(settings.claude_bin) or settings.claude_bin).resolve().parent / "node"
    if obok.exists():
        return str(obok)
    return shutil.which("node") or "node"


def build_command(
    settings: Settings,
    mcp_config_path: Path,
    session_id: str,
    resume: bool,
    voice: bool = False,
    options: RunOptions | None = None,
    files: RunFiles | None = None,
) -> list[str]:
    """Polecenie ``claude -p`` (treść zadania przekazywana na stdin).

    Wszystko, co wiąże agenta, idzie mechanizmami CLI: instrukcja i fragment trybu w plikach
    (``--system-prompt-file`` z granicą cache, ``--append-system-prompt-file``), dopisek dla
    podagentów, plik ``--settings`` profilu (``cli_profiles``), definicje podagentów w pliku,
    jawny tryb uprawnień i effort. Instrukcja jest budowana przy każdym żądaniu
    (``--system-prompt-snapshot off``), więc wznowiona rozmowa dostaje bieżącą treść. Pliki
    przebiegu zapisuje ``przygotuj_pliki`` (bez ``pliki`` — tutaj, obok ``mcp_config_path``).
    """
    options = options or RunOptions(voice=voice)
    if files is None:
        files = prepare_files(settings, options, mcp_config_path.parent)
    tools = session_tools(settings, options)
    code = "Bash" in tools
    allowed = [*ALLOWED_TOOLS, *(tool for tool in tools if tool in ("Agent", "Workflow", *WEB_TOOLS))]
    enabled = set(tools) | (AGENT_TOOLS if "Agent" in tools else set())
    disallowed = [tool for tool in DISALLOWED_TOOLS if tool not in enabled]
    if "Agent" in tools:
        disallowed += AGENT_DENY
    if code:
        # Polecenia Bash zatwierdza hook zgody z ustawień profilu kod (cli_profiles/hooks);
        # reguły niżej to pas bezpieczeństwa — granicą jest piaskownica Nexusa.
        disallowed += CODE_BASH_DENY
    command = [
        settings.claude_bin,
        "-p",
        # Wejście jako strumień wiadomości: pierwsza otwiera zadanie, kolejne to dopiski
        # z czasu pracy (``nexus.dopiski``); echo mówi, kiedy agent je odebrał.
        "--input-format",
        "stream-json",
        "--replay-user-messages",
        "--output-format",
        "stream-json",
        "--verbose",
        "--include-partial-messages",
        "--include-hook-events",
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
    command += ["--resume", session_id] if resume else ["--session-id", session_id]
    return command
