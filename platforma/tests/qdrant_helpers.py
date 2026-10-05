"""Uruchamianie prawdziwych instancji Qdranta z wyrenderowanej konfiguracji w testach."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from paths import SZABLONY
from server.qdrant_client import QdrantError, request
from services import configs
from services.files import czytaj

TEMPLATE = SZABLONY / "qdrant-ecosystem" / "config.yaml.template"
FALLBACK_BINARY = Path("/danaco/uslugi/qdrant/qdrant")
START_ATTEMPTS = 200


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
    """Instancja z szablonu `qdrant-ecosystem`; zwraca port HTTP, po wyjściu zatrzymuje proces."""
    program = binary()
    assert program is not None
    directory = Path(tempfile.mkdtemp(prefix=f"qd-{name}-"))
    port = free_port()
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
    process = subprocess.Popen(
        [program, "--config-path", str(config)],
        cwd=directory,
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_until_ready(port)
        yield port
    finally:
        process.terminate()
        process.wait(timeout=20)
        shutil.rmtree(directory)


def _wait_until_ready(port: int) -> None:
    for _ in range(START_ATTEMPTS):
        try:
            request(port, "/")
            return
        except QdrantError:
            time.sleep(0.1)
    raise AssertionError("Qdrant nie zaczął odpowiadać")


def create_collection(port: int, admin_key: str, name: str) -> None:
    status, _ = request(
        port,
        f"/collections/{name}",
        admin_key,
        "PUT",
        {"vectors": {"size": 4, "distance": "Cosine"}},
    )
    assert status == 200, status
