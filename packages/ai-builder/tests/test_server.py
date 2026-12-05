# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/test_server.py
# Responsibility:   Implements test_server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import asyncio
import os
import signal
import socket
from collections.abc import Iterator

import httpx
import pytest
from nexus_builder_api.factory import Listener, create_internal_app
from nexus_builder_api.server import serve
from nexus_builder_domain.health import HealthRegistry
from nexus_builder_domain.metrics import Metrics

STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM)


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


async def _wait_until_answers(url: str) -> None:
    async with httpx.AsyncClient() as http:
        for _ in range(100):
            try:
                await http.get(url)
                return
            except httpx.ConnectError:
                await asyncio.sleep(0.05)
    raise TimeoutError(url)


@pytest.fixture(autouse=True)
def harmless_stop_signals() -> Iterator[None]:
    """Gdy `serve` nie przejmie sygnału, test ma się przedawnić, a nie zabić proces pytest."""
    saved = {number: signal.signal(number, lambda *_: None) for number in STOP_SIGNALS}
    yield
    for number, handler in saved.items():
        signal.signal(number, handler)


async def test_serve_listens_on_every_port_and_stops_on_sigterm() -> None:
    health, metrics = HealthRegistry(refresh_seconds=10), Metrics.create("0", "api")
    ports = [_free_port(), _free_port()]
    listeners = [Listener(create_internal_app(health, metrics), port) for port in ports]
    task = asyncio.create_task(serve(listeners, health, "WARNING"))
    for port in ports:
        await _wait_until_answers(f"http://127.0.0.1:{port}/health/live")
    os.kill(os.getpid(), signal.SIGTERM)
    await asyncio.wait_for(task, timeout=10)
    assert task.exception() is None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
