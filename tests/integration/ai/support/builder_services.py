# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/support/builder_services.py
# Responsibility:   Implements builder_services.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tymczasowe usługi do testów procesów: klaster PostgreSQL, Valkey i serwer JWKS."""

from __future__ import annotations

import json
import shutil
import socket
import subprocess
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

import pytest

if TYPE_CHECKING:
    from nexus_builder_domain.health import Check

START_TIMEOUT_SECONDS = 30


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def binary(name: str) -> str:
    found = shutil.which(name)
    if found is None:
        pytest.fail(f"Brak programu {name} w PATH; testy integracyjne wymagają go zainstalowanego.")
    return found


def _run(command: list[str]) -> None:
    subprocess.run(command, check=True, capture_output=True, timeout=START_TIMEOUT_SECONDS)


class Cluster(NamedTuple):
    conninfo: str
    url: str


@contextmanager
def postgres_cluster(directory: Path) -> Iterator[Cluster]:
    """Funkcja uruchamia klaster na gnieździe uniksowym i zwraca napis połączenia libpq oraz adres
    SQLAlchemy."""
    data, sockets, port = directory / "data", directory / "sock", free_port()
    sockets.mkdir()
    _run([binary("initdb"), "-D", str(data), "-U", "builder", "-A", "trust", "-E", "UTF8"])
    options = f"-c listen_addresses= -c unix_socket_directories={sockets} -p {port}"
    log = directory / "postgres.log"
    _run([binary("pg_ctl"), "-D", str(data), "-l", str(log), "-o", options, "-w", "start"])
    try:
        yield Cluster(
            conninfo=f"host={sockets} port={port} dbname=postgres user=builder",
            url=f"postgresql://builder@/postgres?host={sockets}&port={port}",
        )
    finally:
        _run([binary("pg_ctl"), "-D", str(data), "-m", "immediate", "stop"])


class ValkeyServer:
    def __init__(self, directory: Path) -> None:
        self.port = free_port()
        self.directory = directory
        self.process: subprocess.Popen[bytes] | None = None

    @property
    def url(self) -> str:
        return f"valkey://127.0.0.1:{self.port}/0"

    def start(self) -> None:
        command = [binary("valkey-server"), "--port", str(self.port), "--bind", "127.0.0.1"]
        command += ["--save", "", "--appendonly", "no", "--dir", str(self.directory)]
        self.process = subprocess.Popen(command, stdout=subprocess.DEVNULL)
        cli = [binary("valkey-cli"), "-p", str(self.port), "ping"]
        for _ in range(100):
            if subprocess.run(cli, capture_output=True, check=False).stdout.strip() == b"PONG":
                return
            threading.Event().wait(0.1)
        raise TimeoutError("Valkey nie odpowiada")

    def stop(self) -> None:
        if self.process is not None:
            self.process.terminate()
            self.process.wait(timeout=START_TIMEOUT_SECONDS)
            self.process = None


@contextmanager
def jwks_server() -> Iterator[str]:
    body = json.dumps({"keys": [{"kty": "oct", "kid": "test"}]}).encode()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/jwks.json"
    finally:
        server.shutdown()
        server.server_close()


async def check_passes(check: Check) -> bool:
    from nexus_builder_domain.health import HealthRegistry

    registry = HealthRegistry(refresh_seconds=10)
    registry.register("probe", check)
    await registry.refresh()
    return registry.ready

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
