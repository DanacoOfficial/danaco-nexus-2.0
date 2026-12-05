# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/diagnostics/claude.py
# Responsibility:   Implements claude.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Kontrole Claude Code CLI, serwera narzędzi MCP i kont modelu."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

from nexus_agent.config import Settings
from nexus_agent.diagnostics import check as diagnostics_check
from nexus_agent.diagnostics.check import Check
from nexus_agent.engine import accounts as cli_accounts


def _token_file(profile: Path, account: cli_accounts.Account) -> Path:
    if account.name == cli_accounts.TOKEN_FILE:
        return profile / cli_accounts.TOKEN_FILE
    return profile / cli_accounts.ACCOUNTS_DIR / account.name


def check_claude_cli(settings: Settings) -> list[Check]:
    """Claude Code CLI: program, profil projektu i token OAuth każdego konta."""
    executable = shutil.which(settings.claude_bin)
    if not executable:
        return [Check("claude cli", False, f"brak programu {settings.claude_bin}")]
    version = diagnostics_check.run_program([executable, "--version"], timeout=30).stdout.strip()
    profile = settings.claude_profile_dir
    results = [Check("claude cli", bool(version), f"{executable} ({version or 'brak wersji'})")]
    accounts = cli_accounts.accounts(profile)
    if not accounts:
        detail = (
            f"brak tokenu: ani {profile / cli_accounts.ACCOUNTS_DIR}/<konto>, "
            f"ani {profile / cli_accounts.TOKEN_FILE}"
        )
        return [*results, Check("token claude", False, detail)]
    for account in accounts:
        file = _token_file(profile, account)
        if cli_accounts.TOKEN_PATTERN.fullmatch(account.token):
            results.append(
                Check(f"token {account.name}", True, f"{file} ({len(account.token)} znaków)")
            )
        else:
            detail = (
                f"{file} – nieprawidłowy format (oczekiwano token OAuth konta); zapisz token ponownie"
            )
            results.append(Check(f"token {account.name}", False, detail))
    return results


async def _list_mcp_tools() -> list[str]:
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "nexus_agent.tools.server"],
        env={**os.environ, "DANACO_NEXUS_2_RUN_ID": str(uuid.uuid4()), "DANACO_NEXUS_2_CONVERSATION_ID": ""},
    )
    async with stdio_client(parameters) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.list_tools()
    return [tool.name for tool in result.tools]


def check_mcp_server() -> Check:
    """Funkcja sprawdza serwer MCP narzędzi: uruchomienie i listę narzędzi."""
    from nexus_agent.tools import registry

    try:
        names = asyncio.run(asyncio.wait_for(_list_mcp_tools(), 120))
    except Exception as error:  # noqa: BLE001 - wynik diagnostyki
        return Check("serwer MCP", False, f"{error.__class__.__name__}: {error}"[:300])
    missing = sorted(set(registry.agent_names()) - set(names))
    return Check(
        "serwer MCP",
        not missing,
        f"{len(names)} narzędzi" + (f"; brak: {missing}" if missing else ""),
    )


def check_claude_online(settings: Settings) -> list[Check]:
    """Krótkie zapytanie testowe przez CLI na każdym koncie (token i dostęp do modelu)."""
    accounts = cli_accounts.accounts(settings.claude_profile_dir)
    if not accounts:
        return [Check("claude online", False, "brak konta Claude do sprawdzenia")]
    return [_check_account_online(settings, account) for account in accounts]


def _check_account_online(settings: Settings, account: cli_accounts.Account) -> Check:
    from nexus_agent.engine.cli_constants import WITHOUT_SETTINGS_FROM_FILE
    from nexus_agent.engine.cli_environment import cli_environment
    from nexus_agent.engine.stream_parser import friendly_error

    name = f"claude online {account.name}"
    with tempfile.TemporaryDirectory() as directory:
        completed = diagnostics_check.run_program(
            [
                settings.claude_bin,
                "-p",
                "Odpowiedz jednym słowem: OK",
                "--model",
                settings.claude_model,
            ]
            + ["--output-format", "json", "--no-session-persistence", "--strict-mcp-config"]
            + [*WITHOUT_SETTINGS_FROM_FILE, "--allowed-tools", "ToolSearch"],
            timeout=180,
            env=cli_environment(settings, Path(directory), account=account),
        )
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        payload = {}
    if completed.returncode == 0 and not payload.get("is_error"):
        return Check(name, True, f"model {settings.claude_model} odpowiada")
    text = completed.stdout + completed.stderr
    kind = cli_accounts.error_kind(text)
    if kind == cli_accounts.LIMIT:
        reason = payload.get("result") if isinstance(payload.get("result"), str) else ""
        return Check(name, False, f"token działa, konto wyczerpało limit użycia {reason}".strip())
    if kind == cli_accounts.LOGIN:
        return Check(
            name,
            False,
            f"token odrzucony — zapisz nowy: deploy/save-token.sh --account {account.name}",
        )
    return Check(name, False, friendly_error(text))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
