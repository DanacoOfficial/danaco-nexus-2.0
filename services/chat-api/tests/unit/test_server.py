# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/unit/test_server.py
# Responsibility:   Implements test_server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uruchomienie procesu: dwa nasłuchy na pętli zwrotnej, zatrzymanie sygnałem, błędy konfiguracji."""

import asyncio
import os
import signal
import socket
from pathlib import Path

import httpx
import pytest

from nexus_chat import server
from nexus_chat.runtime import Runtime
from support.runtime_factory import settings


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


async def _wait_until_live(url: str) -> None:
    async with httpx.AsyncClient() as client:
        for _ in range(100):
            try:
                if (await client.get(url)).status_code == 200:
                    return
            except httpx.TransportError:
                await asyncio.sleep(0.05)
    raise AssertionError(f"nasłuch nie wystartował: {url}")


async def test_serve_exposes_both_ports_and_stops_on_sigterm() -> None:
    api_port, internal_port = _free_port(), _free_port()
    runtime = Runtime.open(settings(api_port, internal_port))
    task = asyncio.create_task(server.serve(runtime))
    await _wait_until_live(f"http://127.0.0.1:{api_port}/health/live")
    async with httpx.AsyncClient() as client:
        metrics = await client.get(f"http://127.0.0.1:{internal_port}/metrics")
        assert metrics.status_code == 200
        assert "nexus_chat_http_requests_total" in metrics.text
    os.kill(os.getpid(), signal.SIGTERM)
    await asyncio.wait_for(task, timeout=10)


def test_main_exits_with_message_on_invalid_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DANACO_NEXUS_2_ENVIRONMENT", raising=False)
    with pytest.raises(SystemExit) as raised:
        server.main()
    assert "konfiguracja usługi niepoprawna" in str(raised.value)


def test_main_starts_service_with_loaded_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    secret = tmp_path / "database-url"
    secret.write_text("postgresql+psycopg://chat@127.0.0.1:1/nexus_chat", encoding="utf-8")
    monkeypatch.setenv("DANACO_NEXUS_2_ENVIRONMENT", "test")
    monkeypatch.setenv("DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE", str(secret))
    monkeypatch.setenv("DANACO_NEXUS_2_ISSUER", "https://identity.test.invalid")
    monkeypatch.setenv("DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET", str(tmp_path / "valkey.sock"))
    started: list[Runtime] = []

    async def fake_serve(runtime: Runtime) -> None:
        started.append(runtime)
        await runtime.close()

    monkeypatch.setattr(server, "serve", fake_serve)
    server.main()
    assert started[0].settings.environment == "test"


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
