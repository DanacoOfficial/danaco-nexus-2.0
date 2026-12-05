# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/test_processes_health.py
# Responsibility:   Implements test_processes_health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Procesy builder uruchomione jak w produkcji: zdrowie, metryki i zamknięcie na sygnał."""

import os
import signal
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest
from builder_services import ValkeyServer, free_port

READY_TIMEOUT_SECONDS = 30
BIN = Path(sys.executable).parent


@dataclass(frozen=True)
class Running:
    http_port: int | None
    metrics_port: int
    process: subprocess.Popen[bytes]

    def get(self, port: int, path: str) -> httpx.Response:
        return httpx.get(f"http://127.0.0.1:{port}{path}", timeout=5)


def _environment(role: str, ports: tuple[int | None, int], **settings: str) -> dict[str, str]:
    prefix = f"DANACO_NEXUS_2_BUILDER_{role.upper()}"
    environment = {
        "PATH": os.environ["PATH"],
        "DANACO_NEXUS_2_BUILDER_ENVIRONMENT": "test",
        "DANACO_NEXUS_2_BUILDER_HEALTH_REFRESH_SECONDS": "0.3",
        "DANACO_NEXUS_2_BUILDER_LOG_LEVEL": "WARNING",
        f"{prefix}_METRICS_PORT": str(ports[1]),
        **settings,
    }
    if ports[0] is not None:
        environment[f"{prefix}_HTTP_PORT"] = str(ports[0])
    return environment


def _wait_for_ready(running: Running) -> None:
    port = running.http_port or running.metrics_port
    deadline = time.monotonic() + READY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if running.process.poll() is not None:
            pytest.fail(f"Proces zakończył się kodem {running.process.returncode}.")
        try:
            if running.get(port, "/health/ready").status_code == 200:
                return
        except httpx.TransportError:
            pass
        time.sleep(0.2)
    pytest.fail("Proces nie osiągnął gotowości w wyznaczonym czasie.")


@contextmanager
def started(role: str, **settings: str) -> Iterator[Running]:
    http_port = None if role == "worker" else free_port()
    ports = (http_port, free_port())
    process = subprocess.Popen(
        [str(BIN / f"nexus-builder-{role}")], env=_environment(role, ports, **settings)
    )
    running = Running(http_port, ports[1], process)
    try:
        yield running
    finally:
        if process.poll() is None:
            process.send_signal(signal.SIGTERM)
        process.wait(timeout=15)


@pytest.fixture
def common(
    database_url: str, valkey: ValkeyServer, jwks_url: str, blob_store: Path
) -> dict[str, str]:
    return {
        "DANACO_NEXUS_2_BUILDER_DATABASE_URL": database_url,
        "DANACO_NEXUS_2_BUILDER_VALKEY_URL": valkey.url,
        "DANACO_NEXUS_2_BUILDER_JWKS_URL": jwks_url,
        "DANACO_NEXUS_2_BUILDER_BLOB_STORE_PATH": str(blob_store),
    }


@pytest.mark.parametrize("role", ["api", "hosting", "worker"])
def test_process_becomes_ready_and_exposes_metrics(role: str, common: dict[str, str]) -> None:
    with started(role, **common) as running:
        _wait_for_ready(running)
        for port in filter(None, (running.http_port, running.metrics_port)):
            assert running.get(port, "/health/live").status_code == 200
            assert running.get(port, "/health/ready").status_code == 200
        metrics = running.get(running.metrics_port, "/metrics").text
        assert f'nexus_builder_build_info{{role="{role}"' in metrics
        assert 'nexus_builder_dependency_up{dependency="database"} 1.0' in metrics
        if running.http_port is not None:
            assert running.get(running.http_port, "/metrics").status_code == 404
        running.process.send_signal(signal.SIGTERM)
        assert running.process.wait(timeout=15) == 0


def test_api_reports_valkey_outage_and_recovers(
    common: dict[str, str], valkey: ValkeyServer
) -> None:
    with started("api", **common) as running:
        _wait_for_ready(running)
        valkey.stop()
        deadline = time.monotonic() + READY_TIMEOUT_SECONDS
        response = running.get(running.http_port or 0, "/health/ready")
        while response.status_code == 200 and time.monotonic() < deadline:
            time.sleep(0.3)
            response = running.get(running.http_port or 0, "/health/ready")
        assert response.status_code == 503
        assert response.json()["failed"] == ["valkey"]
        assert running.get(running.http_port or 0, "/health/live").status_code == 200
        valkey.start()
        _wait_for_ready(running)


def test_process_without_configuration_exits_with_code_78() -> None:
    result = subprocess.run(
        [str(BIN / "nexus-builder-api")],
        env={"PATH": os.environ["PATH"]},
        capture_output=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 78
    assert b"DANACO_NEXUS_2_BUILDER_ENVIRONMENT" in result.stderr

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
