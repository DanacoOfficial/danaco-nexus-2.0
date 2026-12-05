# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/test_process.py
# Responsibility:   Implements test_process.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Punkty wejścia procesów i pętle uruchomieniowe wykonane w procesie testu."""

import asyncio
import logging
import os
import signal
from collections.abc import Iterator
from dataclasses import replace

import httpx
import pytest
from fastapi import FastAPI
from ports import free_port
from settings import make_settings

import nexus_identity.process as process
import nexus_identity.server as server_module
from nexus_identity.app import Listener, create_listeners
from nexus_identity.config import Role
from nexus_identity.health import CheckKind, HealthRegistry
from nexus_identity.logging_setup import JsonFormatter
from nexus_identity.metrics import Metrics
from nexus_identity.server import serve
from nexus_identity.worker import work

BASE = {
    "DANACO_NEXUS_2_IDENTITY_ENVIRONMENT": "test",
    "DANACO_NEXUS_2_IDENTITY_HTTP_PORT": "9217",
    "DANACO_NEXUS_2_IDENTITY_INTERNAL_PORT": "9218",
    "DANACO_NEXUS_2_IDENTITY_VALKEY_URL": "valkey://127.0.0.1:1/0",
}


def fail_on_unhandled_signal(_signum: int, _frame: object) -> None:
    raise AssertionError("SIGTERM dotarł do procesu bez obsługi w pętli zdarzeń")


@pytest.fixture
def guarded_sigterm() -> Iterator[None]:
    """Sygnał bez obsługi w kodzie zakończyłby cały proces testów; tak kończy się tylko testem."""
    previous = signal.signal(signal.SIGTERM, fail_on_unhandled_signal)
    yield
    signal.signal(signal.SIGTERM, previous)


def terminate_later(seconds: float) -> None:
    asyncio.get_running_loop().call_later(seconds, os.kill, os.getpid(), signal.SIGTERM)


@pytest.mark.usefixtures("guarded_sigterm")
async def test_worker_stops_on_signal_and_stops_health(
    healthy_registry: HealthRegistry, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    original_start, original_stop = healthy_registry.start, healthy_registry.stop

    async def start() -> None:
        calls.append("start")
        await original_start()

    async def stop() -> None:
        calls.append("stop")
        await original_stop()

    monkeypatch.setattr(healthy_registry, "start", start)
    monkeypatch.setattr(healthy_registry, "stop", stop)
    terminate_later(0.1)
    await asyncio.wait_for(work(healthy_registry), timeout=10)
    assert calls == ["start", "stop"]


@pytest.mark.usefixtures("guarded_sigterm")
async def test_serve_answers_on_both_ports_until_signal(
    healthy_registry: HealthRegistry, metrics: Metrics
) -> None:
    ports = (free_port(), free_port())
    settings = replace(make_settings(), http_port=ports[0], internal_port=ports[1])
    listeners = create_listeners(settings, healthy_registry, metrics)

    async def probe() -> list[int]:
        codes = []
        async with httpx.AsyncClient() as http:
            for port, path in ((ports[0], "/health/live"), (ports[1], "/metrics")):
                for _ in range(100):
                    try:
                        codes.append((await http.get(f"http://127.0.0.1:{port}{path}")).status_code)
                        break
                    except httpx.TransportError:
                        await asyncio.sleep(0.1)
        terminate_later(0)
        return codes

    codes, _ = await asyncio.wait_for(
        asyncio.gather(probe(), serve(listeners, healthy_registry, "WARNING")), timeout=30
    )
    assert codes == [200, 200]


def test_run_api_reports_missing_configuration(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for name in list(os.environ):
        if name.startswith("DANACO_NEXUS_2_IDENTITY_"):
            monkeypatch.delenv(name)
    with pytest.raises(SystemExit) as stopped:
        process.run_api()
    assert stopped.value.code == process.CONFIGURATION_ERROR_EXIT_CODE == 78
    assert "DANACO_NEXUS_2_IDENTITY_ENVIRONMENT" in capsys.readouterr().err


@pytest.mark.parametrize(("runner", "role"), [("run_api", Role.API), ("run_worker", Role.WORKER)])
def test_runners_start_the_loop_matching_the_role(
    monkeypatch: pytest.MonkeyPatch, runner: str, role: Role
) -> None:
    for name, value in BASE.items():
        monkeypatch.setenv(name, value)
    started: list[str] = []

    async def fake_serve(*_: object) -> None:
        started.append("serve")

    async def fake_work(*_: object) -> None:
        started.append("work")

    monkeypatch.setattr(process, "serve", fake_serve)
    monkeypatch.setattr(process, "work", fake_work)
    getattr(process, runner)()
    assert started == ["serve" if role is Role.API else "work"]


def test_prepared_process_registers_checks_and_reports_dependency_metric(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name, value in BASE.items():
        monkeypatch.setenv(name, value)
    _, health, metrics = process._prepare(Role.API)
    assert [result.name for result in health.report(CheckKind.HEAVY)] == [
        "database",
        "valkey",
        "migrations",
    ]
    assert health.observer is not None
    health.observer("database", True)
    health.observer("valkey", False)
    sample = metrics.registry.get_sample_value
    assert sample("nexus_identity_dependency_up", {"dependency": "database"}) == 1
    assert sample("nexus_identity_dependency_up", {"dependency": "valkey"}) == 0


def test_runner_configures_json_logging(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in {**BASE, "DANACO_NEXUS_2_IDENTITY_LOG_LEVEL": "error"}.items():
        monkeypatch.setenv(name, value)

    async def no_work(*_: object) -> None:
        return None

    monkeypatch.setattr(process, "work", no_work)
    root = logging.getLogger()
    saved = root.handlers[:], root.level
    try:
        process.run_worker()
        assert root.level == logging.ERROR
        assert isinstance(root.handlers[0].formatter, JsonFormatter)
    finally:
        root.handlers[:], root.level = saved[0], saved[1]


def test_servers_do_not_log_access() -> None:
    app = FastAPI()
    servers = server_module._servers([Listener(app, 9999)], "WARNING")
    assert [(item.config.port, item.config.access_log) for item in servers] == [(9999, False)]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
