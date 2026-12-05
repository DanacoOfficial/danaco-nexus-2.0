# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/workspace/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tymczasowy klaster PostgreSQL dla testów gotowości; zatrzymywany i uruchamiany przez testy."""

from __future__ import annotations

import shutil
import socket
import subprocess
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        pytest.fail(f"Brak programu {name} w PATH; testy gotowości wymagają PostgreSQL.")
    return path


@dataclass
class Cluster:
    directory: Path
    port: int

    @property
    def url(self) -> str:
        return f"postgresql://test@/postgres?host={self.directory}&port={self.port}"

    def start(self) -> None:
        options = f"-k {self.directory} -p {self.port} -h ''"
        subprocess.run(
            [
                _tool("pg_ctl"),
                "-D",
                str(self.directory / "data"),
                "-l",
                str(self.directory / "log"),
                "-o",
                options,
                "-w",
                "start",
            ],
            check=True,
            capture_output=True,
        )

    def running(self) -> bool:
        status = subprocess.run(
            [_tool("pg_ctl"), "-D", str(self.directory / "data"), "status"],
            capture_output=True,
            check=False,
        )
        return status.returncode == 0

    def stop(self) -> None:
        subprocess.run(
            [_tool("pg_ctl"), "-D", str(self.directory / "data"), "-m", "fast", "-w", "stop"],
            check=True,
            capture_output=True,
        )


@pytest.fixture(scope="session")
def cluster() -> Iterator[Cluster]:
    directory = Path(tempfile.mkdtemp(prefix="pg-ws-"))
    subprocess.run(
        [_tool("initdb"), "-D", str(directory / "data"), "-U", "test", "--auth=trust"],
        check=True,
        capture_output=True,
    )
    yield Cluster(directory, free_port())
    shutil.rmtree(directory)


@pytest.fixture
def running_cluster(cluster: Cluster) -> Iterator[Cluster]:
    cluster.start()
    yield cluster
    if cluster.running():
        cluster.stop()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
