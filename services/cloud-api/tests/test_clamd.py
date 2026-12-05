# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_clamd.py
# Responsibility:   Implements test_clamd.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import asyncio
import shutil
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from nexus_cloud.scanning import clamd as clamd_client
from support.clamd_instance import ClamdInstance

SHORT_TIMEOUT = 0.3


def test_ping_succeeds_against_running_daemon(clamd_daemon: ClamdInstance) -> None:
    assert asyncio.run(clamd_client.ping(clamd_daemon.socket)) is True


def test_ping_fails_after_daemon_stops(clamd_daemon: ClamdInstance) -> None:
    clamd_daemon.stop()
    assert asyncio.run(clamd_client.ping(clamd_daemon.socket)) is False


def test_ping_fails_when_socket_does_not_exist(tmp_path: Path) -> None:
    assert asyncio.run(clamd_client.ping(str(tmp_path / "missing.sock"))) is False


async def _serve(path: Path, reply: bytes | None) -> asyncio.Server:
    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await reader.readuntil(b"\0")
        if reply is not None:
            writer.write(reply)
            await writer.drain()
        else:
            await asyncio.sleep(5)
        writer.close()

    return await asyncio.start_unix_server(handle, str(path))


@pytest.fixture
def socket_path() -> Iterator[Path]:
    """Krótka ścieżka: gniazda uniksowe mają limit około 100 znaków, a `tmp_path` bywa dłuższy."""
    directory = Path(tempfile.mkdtemp(prefix="nx-"))
    yield directory / "fake.sock"
    shutil.rmtree(directory, ignore_errors=True)


@pytest.mark.parametrize("reply", [b"NOPE\0", b"PONG", None])
def test_ping_fails_on_wrong_or_missing_reply(socket_path: Path, reply: bytes | None) -> None:
    async def scenario() -> bool:
        server = await _serve(socket_path, reply)
        try:
            return await clamd_client.ping(str(socket_path), timeout=SHORT_TIMEOUT)
        finally:
            server.close()

    assert asyncio.run(scenario()) is False

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
