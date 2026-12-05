# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_server_process.py
# Responsibility:   Implements test_server_process.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import os
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Iterator

import httpx
import pytest

from support.process import minimal_process_environment
from support.tokens import bearer

SERVER_START = "from nexus_cloud.server import main; main()"
EXIT_TIMEOUT_SECONDS = 15


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
        return port


def wait_for_listener(port: int, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return
        except OSError:
            time.sleep(0.1)
    raise AssertionError(f"nasłuch na porcie {port} nie ruszył")


@pytest.fixture
def server_ports(
    environment: dict[str, str],
) -> Iterator[tuple[int, int, subprocess.Popen[bytes]]]:
    api_port, internal_port = free_port(), free_port()
    process_environment = {
        **os.environ,
        **environment,
        "DANACO_NEXUS_2_CLOUD_API_PORT": str(api_port),
        "DANACO_NEXUS_2_CLOUD_INTERNAL_PORT": str(internal_port),
    }
    process = subprocess.Popen([sys.executable, "-c", SERVER_START], env=process_environment)
    try:
        wait_for_listener(api_port)
        wait_for_listener(internal_port)
        yield api_port, internal_port, process
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()


def test_server_serves_api_and_internal_ports_and_stops_on_sigterm(
    server_ports: tuple[int, int, subprocess.Popen[bytes]],
) -> None:
    api_port, internal_port, process = server_ports
    api, internal = f"http://127.0.0.1:{api_port}", f"http://127.0.0.1:{internal_port}"
    assert httpx.get(f"{api}/health/live").json() == {"status": "ok"}
    assert httpx.get(f"{api}/health/ready").status_code == 200
    assert httpx.get(f"{api}/metrics").status_code == 404
    assert httpx.get(f"{internal}/metrics").status_code == 200
    assert httpx.get(f"{internal}/health/live").status_code == 404
    assert (
        httpx.get(f"{api}/api/cloud/v1/me", headers=bearer(scope="nexus.cloud.read")).status_code
        == 200
    )
    process.send_signal(signal.SIGTERM)
    assert process.wait(timeout=EXIT_TIMEOUT_SECONDS) == 0


def test_server_listens_only_on_loopback(
    server_ports: tuple[int, int, subprocess.Popen[bytes]],
) -> None:
    api_port, internal_port, _ = server_ports
    listening = subprocess.run(["ss", "-ltn"], capture_output=True, text=True, check=True).stdout
    for port in (api_port, internal_port):
        assert f"127.0.0.1:{port}" in listening
        assert f"0.0.0.0:{port}" not in listening
        assert f"*:{port}" not in listening


def test_server_exits_with_message_on_invalid_configuration() -> None:
    result = subprocess.run(
        [sys.executable, "-c", SERVER_START],
        env=minimal_process_environment(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "DANACO_NEXUS_2_ENVIRONMENT" in result.stderr

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
