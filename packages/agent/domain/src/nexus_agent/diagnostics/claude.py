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
from nexus_agent.diagnostics.check import Check, run_program
from nexus_agent.engine import accounts as cli_accounts


def _token_file(profile: Path, account: cli_accounts.Konto) -> Path:
    if account.nazwa == cli_accounts.PLIK_TOKENU:
        return profile / cli_accounts.PLIK_TOKENU
    return profile / cli_accounts.KATALOG_KONT / account.nazwa


def check_claude_cli(settings: Settings) -> list[Check]:
    """Claude Code CLI: program, profil projektu i token OAuth każdego konta."""
    executable = shutil.which(settings.claude_bin)
    if not executable:
        return [Check("claude cli", False, f"brak programu {settings.claude_bin}")]
    version = run_program([executable, "--version"], timeout=30).stdout.strip()
    profile = settings.claude_profile_dir
    results = [Check("claude cli", bool(version), f"{executable} ({version or 'brak wersji'})")]
    accounts = cli_accounts.konta(profile)
    if not accounts:
        detail = f"brak tokenu: ani {profile / cli_accounts.KATALOG_KONT}/<konto>, ani {profile / cli_accounts.PLIK_TOKENU}"
        return [*results, Check("token claude", False, detail)]
    for account in accounts:
        file = _token_file(profile, account)
        if cli_accounts.WZOR_TOKENU.fullmatch(account.token):
            results.append(Check(f"token {account.nazwa}", True, f"{file} ({len(account.token)} znaków)"))
        else:
            detail = f"{file} – nieprawidłowy format (oczekiwano sk-ant-oat01-…); zapisz token ponownie"
            results.append(Check(f"token {account.nazwa}", False, detail))
    return results


async def _list_mcp_tools() -> list[str]:
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "nexus_agent.tools.server"],
        env={**os.environ, "NEXUS_RUN_ID": str(uuid.uuid4()), "NEXUS_CONVERSATION_ID": ""},
    )
    async with stdio_client(parameters) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.list_tools()
    return [tool.name for tool in result.tools]


def check_mcp_server() -> Check:
    """Serwer MCP narzędzi: uruchomienie i lista narzędzi."""
    from nexus_agent.tools import registry

    try:
        names = asyncio.run(asyncio.wait_for(_list_mcp_tools(), 120))
    except Exception as error:  # noqa: BLE001 - wynik diagnostyki
        return Check("serwer MCP", False, f"{error.__class__.__name__}: {error}"[:300])
    missing = sorted(set(registry.agent_names()) - set(names))
    return Check("serwer MCP", not missing, f"{len(names)} narzędzi" + (f"; brak: {missing}" if missing else ""))


def check_claude_online(settings: Settings) -> list[Check]:
    """Krótkie zapytanie testowe przez CLI na każdym koncie (token i dostęp do modelu)."""
    accounts = cli_accounts.konta(settings.claude_profile_dir)
    if not accounts:
        return [Check("claude online", False, "brak konta Claude do sprawdzenia")]
    return [_check_account_online(settings, account) for account in accounts]


def _check_account_online(settings: Settings, account: cli_accounts.Konto) -> Check:
    from nexus_agent.engine.runner import BEZ_USTAWIEN_Z_PLIKOW, cli_environment, friendly_error

    name = f"claude online {account.nazwa}"
    with tempfile.TemporaryDirectory() as directory:
        completed = run_program(
            [settings.claude_bin, "-p", "Odpowiedz jednym słowem: OK", "--model", settings.claude_model]
            + ["--output-format", "json", "--no-session-persistence", "--strict-mcp-config"]
            + [*BEZ_USTAWIEN_Z_PLIKOW, "--allowed-tools", "ToolSearch"],
            timeout=180,
            env=cli_environment(settings, Path(directory), konto=account),
        )
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        payload = {}
    if completed.returncode == 0 and not payload.get("is_error"):
        return Check(name, True, f"model {settings.claude_model} odpowiada")
    text = completed.stdout + completed.stderr
    kind = cli_accounts.rodzaj_bledu(text)
    if kind == cli_accounts.LIMIT:
        reason = payload.get("result") if isinstance(payload.get("result"), str) else ""
        return Check(name, False, f"token działa, konto wyczerpało limit użycia {reason}".strip())
    if kind == cli_accounts.LOGOWANIE:
        return Check(name, False, f"token odrzucony — zapisz nowy token konta {account.nazwa}")
    return Check(name, False, friendly_error(text))
