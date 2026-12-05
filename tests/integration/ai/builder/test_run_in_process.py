# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Pełne `run` roli w procesie testu: usługi, nasłuch i zamknięcie sygnałem."""

import os
import signal
import threading
from pathlib import Path

import httpx
import pytest
from builder_services import ValkeyServer, free_port
from nexus_builder_api import process
from nexus_builder_domain.settings import Role


def _probe_then_stop(port: int, seen: list[int]) -> None:
    for _ in range(100):
        try:
            seen.append(httpx.get(f"http://127.0.0.1:{port}/health/ready", timeout=2).status_code)
            if seen[-1] == 200:
                break
        except httpx.TransportError:
            pass
        threading.Event().wait(0.1)
    os.kill(os.getpid(), signal.SIGTERM)


def test_run_serves_worker_until_sigterm(
    monkeypatch: pytest.MonkeyPatch,
    database_url: str,
    valkey: ValkeyServer,
    tmp_path: Path,
) -> None:
    port = free_port()
    for name, value in {
        "NEXUS_BUILDER_ENVIRONMENT": "test",
        "NEXUS_BUILDER_BLOB_STORE_PATH": str(tmp_path),
        "NEXUS_BUILDER_WORKER_METRICS_PORT": str(port),
        "NEXUS_BUILDER_DATABASE_URL": database_url,
        "NEXUS_BUILDER_VALKEY_URL": valkey.url,
        "NEXUS_BUILDER_HEALTH_REFRESH_SECONDS": "0.2",
        "NEXUS_BUILDER_LOG_LEVEL": "WARNING",
    }.items():
        monkeypatch.setenv(name, value)
    seen: list[int] = []
    prober = threading.Thread(target=_probe_then_stop, args=(port, seen))
    prober.start()
    process.run(Role.WORKER)
    prober.join(timeout=10)
    assert seen[-1] == 200
