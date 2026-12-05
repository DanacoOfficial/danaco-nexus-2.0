# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/server.py
# Responsibility:   Implements server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uruchomienie kilku nasłuchów HTTP w jednym procesie z wspólnym zamknięciem na sygnał."""

from __future__ import annotations

import asyncio
import contextlib
import signal
from collections.abc import Iterator

import uvicorn
from nexus_builder_domain.health import HealthRegistry
from nexus_builder_domain.settings import BIND_HOST

from .factory import Listener


class _Server(uvicorn.Server):
    """Zamknięciem sterują sygnały przechwycone w `serve`, nie pojedynczy serwer."""

    @contextlib.contextmanager
    def capture_signals(self) -> Iterator[None]:
        yield


def _servers(listeners: list[Listener], log_level: str) -> list[_Server]:
    return [
        _Server(
            uvicorn.Config(
                listener.app,
                host=BIND_HOST,
                port=listener.port,
                log_config=None,
                log_level=log_level.lower(),
                access_log=False,
            )
        )
        for listener in listeners
    ]


def _stop_on_signals(servers: list[_Server]) -> None:
    loop = asyncio.get_running_loop()

    def stop() -> None:
        for server in servers:
            server.should_exit = True

    for number in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(number, stop)


async def serve(listeners: list[Listener], health: HealthRegistry, log_level: str) -> None:
    servers = _servers(listeners, log_level)
    _stop_on_signals(servers)
    await health.start()
    try:
        await asyncio.gather(*(server.serve() for server in servers))
    finally:
        await health.stop()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
