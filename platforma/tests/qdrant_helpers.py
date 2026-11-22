# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Uruchamianie prawdziwych instancji Qdranta z wyrenderowanej konfiguracji w testach."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

from paths import SZABLONY
from server.qdrant_client import QdrantError, request
from services import configs
from services.files import czytaj

TEMPLATE = SZABLONY / "qdrant-ecosystem" / "config.yaml.template"
FALLBACK_BINARY = Path("/danaco-nexus/danaco-services/qdrant/qdrant")
START_ATTEMPTS = 200
START_RETRIES = 3
LISTEN = "0A"


def binary() -> str | None:
    found = shutil.which("qdrant")
    if found:
        return found
    return str(FALLBACK_BINARY) if FALLBACK_BINARY.is_file() else None


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@contextmanager
def qdrant_instance(name: str, admin_key: str | None) -> Iterator[int]:
    """Instancja z szablonu `qdrant-ecosystem`; zwraca port HTTP, po wyjściu zatrzymuje proces.

    Port z `free_port` może zająć inny proces przed startem Qdranta (równoległe kontrole jakości), więc
    gotowość wymaga gniazda nasłuchującego należącego do uruchomionego procesu; gdy proces
    zakończy się przy starcie, próba jest powtarzana na nowych portach.
    """
    for _ in range(START_RETRIES):
        directory = Path(tempfile.mkdtemp(prefix=f"qd-{name}-"))
        port = free_port()
        process = _start(name, admin_key, directory, port)
        try:
            if _wait_until_ready(process, port):
                yield port
                return
        finally:
            process.terminate()
            process.wait(timeout=20)
            shutil.rmtree(directory)
    raise AssertionError(f"Qdrant nie wystartował w {START_RETRIES} próbach")


def _start(name: str, admin_key: str | None, directory: Path, port: int) -> subprocess.Popen[bytes]:
    program = binary()
    assert program is not None
    values = {
        "QDRANT_INSTANCE": name,
        "QDRANT_DATA": str(directory / "data"),
        "QDRANT_HTTP_PORT": str(port),
        "QDRANT_GRPC_PORT": str(free_port()),
    }
    config = directory / "config.yaml"
    config.write_text(configs.renderuj(czytaj(TEMPLATE), values), encoding="utf-8")
    environment = {key: value for key, value in os.environ.items() if not key.startswith("QDRANT")}
    if admin_key:
        environment["QDRANT__SERVICE__API_KEY"] = admin_key
    return subprocess.Popen(
        [program, "--config-path", str(config)],
        cwd=directory,
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _wait_until_ready(process: subprocess.Popen[bytes], port: int) -> bool:
    """Prawda, gdy proces nasłuchuje na porcie i odpowiada; fałsz, gdy zakończył się przy starcie."""
    for _ in range(START_ATTEMPTS):
        if process.poll() is not None:
            return False
        if _listens(process.pid, port):
            try:
                request(port, "/")
                return True
            except QdrantError:
                pass
        time.sleep(0.1)
    raise AssertionError("Qdrant nie zaczął odpowiadać")


def _listens(pid: int, port: int) -> bool:
    """Czy proces ma gniazdo TCP w stanie LISTEN na porcie (`/proc/net/tcp*` i `/proc/<pid>/fd`)."""
    inodes = set()
    for table in ("/proc/net/tcp", "/proc/net/tcp6"):
        with suppress(OSError):
            for line in Path(table).read_text().splitlines()[1:]:
                fields = line.split()
                if fields[3] == LISTEN and int(fields[1].rsplit(":", 1)[1], 16) == port:
                    inodes.add(fields[9])
    for descriptor in Path(f"/proc/{pid}/fd").iterdir():
        with suppress(OSError):
            if os.readlink(descriptor).removeprefix("socket:[").removesuffix("]") in inodes:
                return True
    return False


def create_collection(port: int, admin_key: str, name: str) -> None:
    status, _ = request(
        port,
        f"/collections/{name}",
        admin_key,
        "PUT",
        {"vectors": {"size": 4, "distance": "Cosine"}},
    )
    assert status == 200, status
