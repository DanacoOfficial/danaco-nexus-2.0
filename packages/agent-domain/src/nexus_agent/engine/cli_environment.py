# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/cli_environment.py
# Responsibility:   Implements cli_environment.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Środowisko procesu CLI: token konta, profil, ustawienia i zmienne."""

from __future__ import annotations

import json
import logging
import os
import uuid
from pathlib import Path
from typing import Any

from nexus_agent.config import Settings
from nexus_agent.db import (
    ADMIN_OWNER,
)
from nexus_agent.engine import accounts
from nexus_agent.engine.cli_constants import MCP_DESCRIPTION_LIMIT
from nexus_agent.engine.cli_sessions import account_config_directory, account_key
from nexus_agent.engine.run_errors import RunOptions
from nexus_agent.sandbox import bwrap_constants, model_gateway, sandbox_environment

logger = logging.getLogger(__name__)


def read_oauth_token(profile: Path) -> str:
    """Funkcja zwraca token OAuth konta Claude wybranego teraz do pracy (``nexus.agent.konta``;
    pusty, gdy brak)."""
    account = accounts.choose(profile)
    return account.token if account else ""


def cli_environment(
    settings: Settings,
    run_dir: Path,
    code: bool = False,
    account: accounts.Account | None = None,
    owner: uuid.UUID = ADMIN_OWNER,
) -> dict[str, str]:
    """Środowisko procesu CLI: katalog konta, token OAuth konta Claude, zmienne usługi, limity MCP.

    Bez ``konto`` token daje konto Claude wybrane teraz (pierwsze bez przerwy po limicie).
    ``wlasciciel`` to konto Nexusa: dostaje własny ``CLAUDE_CONFIG_DIR`` i katalog sesji
    (``CLAUDE_CODE_PROJECT_DIR_NAME``), więc stan CLI i zapisy rozmów kont się nie mieszają.
    Zmienne usługi (wyłączenia funkcji CLI, limity podagentów, TTL cache) pochodzą z pliku
    ``nexus-<profil>.variables.txt`` (``zmienne_cli``).
    """
    profile = settings.claude_profile_dir
    env = dict(os.environ)
    # Droga do modelu pochodzi wyłącznie z ustawień agenta, nigdy ze środowiska serwera.
    for name in GATEWAY_VARIABLES:
        env.pop(name, None)
    env.update(cli_variables(settings, CODE_PROFILE if code else CHAT_PROFILE))
    env["CLAUDE_CONFIG_DIR"] = str(account_config_directory(profile, owner))
    env["CLAUDE_CODE_PROJECT_DIR_NAME"] = account_key(owner)
    env["HOME"] = str(profile.parent)
    if model_gateway.configured(settings.model_gateway_url):
        # Brama modeli Danaco (D2): proces bez sandboxa i bez narzędzi łączy się z bramą wprost;
        # przebieg w sandboxie dostaje zamiast tych zmiennych relay bramy (run_launch).
        env.pop("CLAUDE_CODE_OAUTH_TOKEN", None)
        env.update(model_gateway.direct_variables(gateway_config(settings, owner)))
    else:
        if account is None:
            account = accounts.choose(profile)
        if account is not None:
            env["CLAUDE_CODE_OAUTH_TOKEN"] = account.token
    env["DISABLE_AUTOUPDATER"] = "1"
    # Wbudowani agenci CLI (general-purpose, Explore, Plan…) z instrukcjami dostawcy znikają;
    # zostają wyłącznie podagenci Nexusa z --agents.
    env["CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS"] = "1"
    # Twardy limit równoległych podagentów i zakaz zlecania dalej (podagent nie powołuje
    # podagentów).
    env["CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS"] = str(max(1, settings.max_subagents))
    env["CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"] = "1"
    env["MCP_TIMEOUT"] = str(settings.mcp_startup_timeout_s * 1000)
    env["CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH"] = str(MCP_DESCRIPTION_LIMIT)
    env["MCP_TOOL_TIMEOUT"] = str(settings.tool_timeout_minutes * 60 * 1000)
    env["MAX_MCP_OUTPUT_TOKENS"] = str(settings.max_tool_output_tokens)
    if settings.max_output_tokens:
        env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(settings.max_output_tokens)
    env["TMPDIR"] = str(run_dir)
    if code:
        # Commity agenta w przestrzeni projektu; git nigdy nie pyta o hasło.
        env["GIT_AUTHOR_NAME"] = env["GIT_COMMITTER_NAME"] = settings.code_git_name
        env["GIT_AUTHOR_EMAIL"] = env["GIT_COMMITTER_EMAIL"] = settings.code_git_email
        env["GIT_TERMINAL_PROMPT"] = "0"
    return env


#: Zmienne wybierają drogę procesu CLI do modelu; ustawia je wyłącznie ``cli_environment``.
GATEWAY_VARIABLES = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_CUSTOM_HEADERS",
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
)


def gateway_config(settings: Settings, owner: uuid.UUID) -> model_gateway.GatewayConfig:
    """Funkcja zwraca konfigurację bramy modeli dla konta Nexusa z ustawień instalacji."""
    return model_gateway.gateway_config(
        settings.model_gateway_url, settings.model_gateway_key_file, str(owner)
    )


# Sekcja obejmuje konfiguracja CLI agenta (cli_profiles) i pliki przebiegu.

#: Profile konfiguracji CLI: rozmowa (czat, research, strona) i praca na kodzie.
CHAT_PROFILE = "chat"


CODE_PROFILE = "code"


def cli_config_directory(settings: Settings) -> Path:
    """Katalog profili CLI dostarczany z pakietem (albo ``DANACO_NEXUS_2_CLAUDE_CONFIG_DIR``)."""
    if settings.claude_config_dir is not None:
        return settings.claude_config_dir
    return Path(__file__).resolve().parent / "cli_profiles"


def config_profile(options: RunOptions) -> str:
    return (
        CODE_PROFILE if options.mode == "code" and options.workspace is not None else CHAT_PROFILE
    )


def cli_settings(settings: Settings, profile: str) -> dict[str, Any]:
    """Plik ``--settings`` profilu z katalogu profili CLI."""
    file = cli_config_directory(settings) / f"nexus-{profile}.settings.json"
    data = json.loads(file.read_text(encoding="utf-8"))
    data.pop("$schema", None)
    return data


def cli_variables(settings: Settings, profile: str) -> dict[str, str]:
    """Zmienne procesu CLI z ``nexus-<profil>.variables.txt`` (bez wartości ``<…>``).

    Brak pliku nie zatrzymuje pracy (na przykład testy bez katalogu wydania) — zostaje sama część
    ustalana przez runner; diagnostyka (``doctor``) zgłasza go jako błąd.
    """
    file = cli_config_directory(settings) / f"nexus-{profile}.variables.txt"
    try:
        rows = file.read_text(encoding="utf-8").splitlines()
    except OSError:
        logger.warning("Brak pliku zmiennych CLI %s", file)
        return {}
    result: dict[str, str] = {}
    for row in rows:
        row = row.strip()
        if not row or row.startswith("#") or "=" not in row:
            continue
        name, value = row.split("=", 1)
        if not value.startswith("<"):
            result[name.strip()] = value.strip()
    return result


def run_effort(settings: Settings, options: RunOptions) -> str:
    """Funkcja zwraca effort jawnie według trybu: głos > ``DANACO_NEXUS_2_CLAUDE_EFFORT`` >
    ``claude_effort_by_mode``."""
    if options.voice and settings.claude_voice_effort:
        return settings.claude_voice_effort
    if settings.claude_effort:
        return settings.claude_effort
    pairs = dict(
        para.split("=", 1)
        for para in (entry.strip() for entry in settings.claude_effort_by_mode.split(","))
        if "=" in para
    )
    return pairs.get(options.mode, "") or pairs.get("chat", "")


#: Zmienne, których proces CLI naprawdę potrzebuje w piaskownicy.
#:
#: Wszystko poza tym wykazem zostaje po stronie serwera. Nie ma tu żadnej zmiennej
#: ``DANACO_NEXUS_2_*``: konfiguracja instalacji (adres bazy, ścieżki do plików z kluczem Stripe
#: i hasłem chmury) nie jest agentowi do niczego potrzebna, a wypisuje się jednym
#: poleceniem. Serwer narzędzi MCP stoi poza piaskownicą i ma swoje własne środowisko.
#: Zmienne pośrednika sieci (``HTTPS_PROXY``, ``HTTP_PROXY`` i ``NO_PROXY`` na przekaźnik
#: ``127.0.0.1:3128``) dokłada ``bwrap.polecenie(…, posrednik=…)`` — po tym wykazie,
#: więc nie da się ich odfiltrować, a Claude Code bierze z nich drogę do modelu.
CLI_PREFIXES = ("CLAUDE_", "ANTHROPIC_", "MCP_", "GIT_", "DISABLE_", "MAX_MCP_")


def filter_cli_environment(env: dict[str, str]) -> dict[str, str]:
    """Środowisko procesu CLI wewnątrz piaskownicy: wykaz podstawowy plus ustawienia CLI."""
    chosen = {
        name: value
        for name, value in env.items()
        if name.startswith(CLI_PREFIXES) or name in bwrap_constants.ALLOWED_ENV_VARS
    }
    return sandbox_environment.base_environment(chosen)


def pipe_token(env: dict[str, str]) -> tuple[dict[str, str], int | None]:
    """Środowisko CLI w piaskownicy z tokenem w potoku zamiast w zmiennej.

    Zmienna środowiska procesu CLI jest w piaskownicy do odczytu z ``/proc/<pid>/environ``
    przez każde polecenie Bash agenta (ten sam użytkownik, ta sama przestrzeń PID). CLI czyta
    token z deskryptora ``CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR`` do końca strumienia i nie
    zapisuje go na dysk, a opróżniony potok nie oddaje już niczego przez ``/proc/<pid>/fd``.
    Zwraca środowisko i koniec potoku do odczytu (``pass_fds``; zamyka wywołujący po starcie).
    """
    environment = dict(env)
    token = environment.pop("CLAUDE_CODE_OAUTH_TOKEN", "")
    if not token:
        return environment, None
    read, write = os.pipe()
    try:
        # Token mieści się w buforze potoku, więc zapis nie czeka na czytelnika.
        os.write(write, (token + "\n").encode("utf-8"))
    except BaseException:
        os.close(read)
        raise
    finally:
        os.close(write)
    environment["CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR"] = str(read)
    return environment, read

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
