# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_runner_sandbox.py
# Responsibility:   Implements test_runner_sandbox.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Piaskownica procesu CLI w przebiegu: sieć, odmowa pracy bez piaskownicy i jej wyłączenie."""

from __future__ import annotations

import os
import stat
import sys
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from nexus_agent.account_services import AccountServices, ConfiguredPlanPolicy
from nexus_agent.config import Settings
from nexus_agent.db import (
    Conversation,
    Database,
    Run,
)
from nexus_agent.engine.runner import AgentRunner
from nexus_agent.sandbox import bwrap_runtime
from sqlalchemy import update

from support.credit_ledger import InMemoryCreditLedger
from support.run_setup import calls, events, prepare

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="grupy procesów i skrypty wykonywalne POSIX"
)


def metered(settings: Settings, ledger: InMemoryCreditLedger) -> AccountServices:
    return AccountServices(credits=ledger, plans=ConfiguredPlanPolicy(settings))


# Sekcja obejmuje piaskownica w poleceniu CLI.


def test_cli_command_is_wrapped_in_sandbox(tmp_path: Path) -> None:
    """Domyślnie proces CLI startuje w zamkniętej przestrzeni montowań, nie wprost."""
    from nexus_agent.sandbox import bwrap

    if not bwrap_runtime.available():
        pytest.skip("bwrap niedostępny")
    project = tmp_path / "projekt"
    project.mkdir()
    wrapped = bwrap.command(
        bwrap_runtime.find_bwrap(), ["claude", "-p"], cwd=project, write=(project,)
    )
    assert wrapped[0].endswith("bwrap")
    assert wrapped[-2:] == ["claude", "-p"]
    assert "--unshare-all" in wrapped
    assert str(project) in wrapped


def test_sandbox_has_no_host_network_by_default(tmp_path: Path) -> None:
    """KR-2: bez ``--share-net`` pętla zwrotna serwera (API, Qdrant, chmura) jest poza zasięgiem."""
    from nexus_agent.sandbox import bwrap

    default = bwrap.command("bwrap", ["claude", "-p"], cwd=tmp_path, write=(tmp_path,))
    assert "--unshare-all" in default and "--share-net" not in default
    fallback = bwrap.command(
        "bwrap", ["claude", "-p"], cwd=tmp_path, write=(tmp_path,), network=True
    )
    assert "--share-net" in fallback


def test_link_gives_process_proxy_instead_of_host_network(tmp_path: Path) -> None:
    """Jedna droga dla CLI, terminala Kod i run_program: katalog łącza, zmienne
    proxy, przekaźnik."""
    from nexus_agent.sandbox import bwrap, bwrap_constants, network_proxy

    with network_proxy.Join() as join:
        wrapped = bwrap.command(
            "bwrap",
            ["claude", "-p"],
            cwd=tmp_path,
            write=(tmp_path,),
            process_environment={"PATH": "/usr/bin", "HTTPS_PROXY": "http://obcy:8080"},
            proxy=join,
        )
        with pytest.raises(ValueError, match="wykluczają"):
            bwrap.command(
                "bwrap", ["true"], cwd=tmp_path, write=(tmp_path,), network=True, proxy=join
            )
    assert "--share-net" not in wrapped
    variables = {
        wrapped[i + 1]: wrapped[i + 2] for i, part in enumerate(wrapped) if part == "--setenv"
    }
    assert variables["HTTPS_PROXY"] == variables["HTTP_PROXY"] == "http://127.0.0.1:3128", (
        "przekaźnik wygrywa"
    )
    assert variables["NO_PROXY"] == "localhost,127.0.0.1,::1"
    assert str(join.directory) in wrapped, "katalog z gniazdem pośrednika zamontowany do zapisu"
    # Najpierw działa przekaźnik, potem uruchamia się program z niezmienionymi argumentami.
    end = wrapped[wrapped.index("--") + 1 :]
    if end[0] == bwrap_constants.PRLIMIT:
        # Twardy limit zrzutu pamięci obejmuje przekaźnik i program.
        assert end[1:3] == ["--core=0:0", "--"]
        end = end[3:]
    assert end[0] == network_proxy.SHELL and "przekaznik.py" in end[2]
    assert end[-2:] == ["claude", "-p"]


def test_host_network_only_on_explicit_request() -> None:
    """``DANACO_NEXUS_2_SANDBOX_NETWORK=host`` to wyjście awaryjne; literówka nie otwiera pętli
    zwrotnej."""
    from nexus_agent.sandbox.policy import host_network_enabled

    assert host_network_enabled(Settings()) is False
    assert host_network_enabled(Settings(sandbox_network=" Host ")) is True
    assert host_network_enabled(Settings(sandbox_network="hosta")) is False


def test_setting_disables_sandbox_in_run() -> None:
    """Wyłącznik jest świadomą decyzją operatora, nie stanem domyślnym."""
    from nexus_agent.sandbox.policy import sandbox_active

    assert sandbox_active(Settings(sandbox_enabled=False)) is False


# Sekcja obejmuje piaskownica zamknięta przy awarii.


@pytest.fixture
def bwrap_not_works(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Atrapa ``bwrap``, która nie uruchamia procesu — jak przy zablokowanych przestrzeniach nazw.

    Sprawność ``bwrap`` jest zapamiętana w procesie, więc pamięć czyścimy przed testem i po nim,
    póki atrapa stoi jeszcze w ``PATH`` — inaczej jej wynik widziałyby kolejne testy.
    """

    directory = tmp_path / "atrapa-bwrap"
    directory.mkdir()
    stub = directory / "bwrap"
    stub.write_text(
        "#!/bin/sh\necho 'bwrap: setting up uid map: Permission denied' >&2\nexit 1\n",
        encoding="utf-8",
    )
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{directory}{os.pathsep}{os.environ.get('PATH', os.defpath)}")
    bwrap_runtime.available.cache_clear()
    try:
        yield stub
    finally:
        bwrap_runtime.available.cache_clear()


async def client_account(database: Database, conversation_id: uuid.UUID) -> uuid.UUID:
    """Rozmowa przechodzi na nowe konto klienta portalu; zwraca jego identyfikator."""
    client = uuid.uuid4()
    async with database.session() as session:
        await session.execute(
            update(Conversation).where(Conversation.id == conversation_id).values(owner_id=client)
        )
    return client


async def test_broken_bwrap_customer_account_refuses_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bwrap_not_works: Path
) -> None:
    """Niedziałający ``bwrap`` nie może dać agentowi konta klienta całego dysku serwera.

    Wcześniej proces roboczy zapisywał ostrzeżenie i uruchamiał CLI wprost: agent klienta
    widział kod Nexusa, cudze projekty i zapisy sesji wszystkich kont. Teraz zadanie kończy
    się czytelną odmową, zanim cokolwiek ruszy, i nie zdejmuje kredytów.
    """
    from nexus_agent.engine.run_errors import MissingSandbox

    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    settings = settings.model_copy(update={"sandbox_enabled": True})
    assert bwrap_runtime.find_bwrap() == str(bwrap_not_works)
    assert bwrap_runtime.available() is False
    client = await client_account(database, conversation_id)
    ledger = InMemoryCreditLedger()
    ledger.grant(client, 10)

    await AgentRunner(settings, database, services=metered(settings, ledger)).execute(run_id)

    denial = str(MissingSandbox())
    async with database.session() as session:
        run = await session.get(Run, run_id)
        conversation = await session.get(Conversation, conversation_id)
    assert run is not None and run.status == "failed" and run.error == denial
    assert not log.exists(), "CLI konta klienta nie może wystartować bez piaskownicy"
    # Odmowa przed sesją CLI i katalogiem zadania: po zadaniu nic nie zostaje.
    assert conversation is not None and conversation.claude_session_id is None
    assert not (settings.work_dir / f"cli-{run_id}").exists()
    end = [event for event in await events(database, run_id) if event.type == "run.failed"]
    assert end and end[-1].data["error"] == denial
    assert await ledger.balance(client) == 10
    assert not ledger.spent_by_run(run_id)


async def test_broken_bwrap_refuses_administrator_account_too(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bwrap_not_works: Path
) -> None:
    """Włączony sandbox z niedziałającym ``bwrap`` odmawia także kontu administratora instalacji.

    Wcześniej konto administratora pracowało wtedy bez sandboxu, więc awaria ``bwrap`` po cichu
    dawała agentowi cały dysk serwera. Praca bez sandboxu wymaga jawnego ``sandbox_enabled=False``.
    """
    from nexus_agent.engine.run_errors import MissingSandbox

    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    settings = settings.model_copy(update={"sandbox_enabled": True})

    await AgentRunner(settings, database).execute(run_id)

    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and run.error == str(MissingSandbox())
    assert not log.exists(), "CLI nie może wystartować bez sandboxu przy włączonym sandboxie"


async def test_disabled_sandbox_lets_administrator_account_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Jawne ``sandbox_enabled=False`` służy diagnostyce na koncie administratora instalacji."""
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    assert settings.sandbox_enabled is False

    await AgentRunner(settings, database).execute(run_id)

    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "done", run.error
    assert len(calls(log)) == 1


async def test_disabled_sandbox_customer_account_refuses_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Wyłącznik ``sandbox_enabled`` służy diagnostyce właściciela instalacji, nie kontom klientów.

    Tak samo terminal modułu Kod: bez piaskownicy polecenie konta klienta dostaje odmowę.
    """
    from nexus_agent.engine.run_errors import MissingSandbox

    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    assert settings.sandbox_enabled is False
    await client_account(database, conversation_id)

    await AgentRunner(settings, database).execute(run_id)

    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and run.error == str(MissingSandbox())
    assert not log.exists()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
