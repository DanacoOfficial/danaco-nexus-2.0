# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/accounts/test_processes.py
# Responsibility:   Implements test_processes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Procesy uruchomione jak w produkcji: zdrowie, metryki, awaria zależności i zamknięcie."""

import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest
from nexus_identity.migrate import main as migrate

from services import Cluster, ValkeyServer, free_port

READY_TIMEOUT_SECONDS = 30
BIN = Path(sys.executable).parent
VERSIONS = Path(__file__).resolve().parents[3] / "databases" / "migrations" / "accounts" / "versions"


@dataclass(frozen=True)
class Running:
    http_port: int | None
    internal_port: int | None
    process: subprocess.Popen[bytes]

    def get(self, port: int, path: str, **headers: str) -> httpx.Response:
        return httpx.get(f"http://127.0.0.1:{port}{path}", headers=headers, timeout=5)


def wait_until(condition: Callable[[], bool]) -> None:
    deadline = time.monotonic() + READY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        try:
            if condition():
                return
        except httpx.TransportError:
            pass
        time.sleep(0.2)
    pytest.fail("Warunek nie został spełniony w wyznaczonym czasie.")


@contextmanager
def started(role: str, settings: dict[str, str]) -> Iterator[Running]:
    ports = (free_port(), free_port()) if role == "api" else (None, None)
    environment = {
        "PATH": os.environ["PATH"],
        "DANACO_NEXUS_2_IDENTITY_ENVIRONMENT": "test",
        "DANACO_NEXUS_2_IDENTITY_HEALTH_REFRESH_SECONDS": "0.3",
        "DANACO_NEXUS_2_IDENTITY_LOG_LEVEL": "WARNING",
        **settings,
    }
    if ports[0] is not None and ports[1] is not None:
        environment["DANACO_NEXUS_2_IDENTITY_HTTP_PORT"] = str(ports[0])
        environment["DANACO_NEXUS_2_IDENTITY_INTERNAL_PORT"] = str(ports[1])
    process = subprocess.Popen([str(BIN / f"accounts-{role}")], env=environment)
    try:
        yield Running(ports[0], ports[1], process)
    finally:
        if process.poll() is None:
            process.send_signal(signal.SIGTERM)
        process.wait(timeout=15)


@pytest.fixture
def common(
    cluster: Cluster, valkey: ValkeyServer, monkeypatch: pytest.MonkeyPatch
) -> Iterator[dict[str, str]]:
    monkeypatch.setenv("DANACO_NEXUS_2_IDENTITY_MIGRATOR_DATABASE_URL", cluster.url)
    monkeypatch.setenv("DANACO_NEXUS_2_IDENTITY_MIGRATIONS_PATH", str(VERSIONS))
    migrate(["upgrade"])
    yield {
        "DANACO_NEXUS_2_IDENTITY_DATABASE_CONNINFO": cluster.conninfo,
        "DANACO_NEXUS_2_IDENTITY_VALKEY_URL": valkey.url,
    }
    migrate(["downgrade", "base"])


def test_api_serves_health_on_both_ports_and_metrics_on_internal(
    common: dict[str, str],
) -> None:
    with started("api", common) as running:
        assert running.http_port is not None and running.internal_port is not None
        port = running.http_port
        wait_until(lambda: running.get(port, "/health/live").status_code == 200)
        wait_until(lambda: running.get(port, "/health/ready").status_code == 200)
        heavy = running.get(running.http_port, "/health/ready?kind=heavy")
        assert heavy.status_code == 200
        proxied = running.get(running.http_port, "/health/live", **{"X-Forwarded-For": "1.2.3.4"})
        assert proxied.status_code == 403
        metrics = running.get(running.internal_port, "/metrics").text
        assert 'nexus_identity_dependency_up{dependency="database"} 1.0' in metrics
        assert running.get(running.http_port, "/metrics").status_code == 404
        running.process.send_signal(signal.SIGTERM)
        assert running.process.wait(timeout=15) == 0


def test_api_reports_valkey_outage_and_recovers(
    common: dict[str, str], valkey: ValkeyServer
) -> None:
    with started("api", common) as running:
        assert running.http_port is not None
        port = running.http_port
        wait_until(lambda: running.get(port, "/health/ready").status_code == 200)
        valkey.stop()
        wait_until(lambda: running.get(port, "/health/ready").status_code == 503)
        failed = [
            entry["name"]
            for entry in running.get(port, "/health/ready").json()["checks"]
            if not entry["ok"]
        ]
        assert failed == ["valkey"]
        assert running.get(port, "/health/live").status_code == 200
        valkey.start()
        wait_until(lambda: running.get(port, "/health/ready").status_code == 200)


def test_worker_runs_and_stops_on_signal(common: dict[str, str]) -> None:
    with started("worker", common) as running:
        time.sleep(1.5)
        assert running.process.poll() is None
        running.process.send_signal(signal.SIGTERM)
        assert running.process.wait(timeout=15) == 0


@pytest.mark.parametrize("command", ["accounts-api", "accounts-worker"])
def test_process_without_configuration_exits_with_code_78(command: str) -> None:
    result = subprocess.run(
        [str(BIN / command)],
        env={"PATH": os.environ["PATH"]},
        capture_output=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 78
    assert b"DANACO_NEXUS_2_IDENTITY_ENVIRONMENT" in result.stderr

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
