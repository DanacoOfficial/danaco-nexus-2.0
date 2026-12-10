# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/server.py
# Responsibility:   Implements server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uruchomienie procesu usługi: dwa nasłuchy (API i wewnętrzny) w jednej pętli zdarzeń."""

import asyncio
import logging
import signal
from collections.abc import Iterator
from contextlib import contextmanager

import uvicorn
from starlette.types import ASGIApp

from nexus_chat.app import create_api_app
from nexus_chat.broker import protocol
from nexus_chat.config import LISTEN_HOST, Settings, SettingsError
from nexus_chat.internal_app import create_internal_app
from nexus_chat.runtime import Runtime


class _Listener(uvicorn.Server):
    """Sygnały obsługuje proces (jedna pętla, dwa nasłuchy), więc serwer nie przechwytuje ich sam."""

    @contextmanager
    def capture_signals(self) -> Iterator[None]:
        yield


#: Biblioteka WebSocket odrzuca kodem 1009 ramki ponad ten rozmiar; mniejsze ramki ponad
#: `MAX_CLIENT_FRAME_BYTES` zamyka broker kodem 4413.
WS_TRANSPORT_MAX_BYTES = 1024 * 1024


def listener(app: ASGIApp, port: int) -> uvicorn.Server:
    config = uvicorn.Config(
        app,
        host=LISTEN_HOST,
        port=port,
        log_level="warning",
        access_log=False,
        ws="websockets-sansio",
        ws_max_size=WS_TRANSPORT_MAX_BYTES,
        ws_ping_interval=None,
    )
    return _Listener(config)


async def serve(runtime: Runtime) -> None:
    settings = runtime.settings
    servers = [
        listener(create_api_app(runtime), settings.api_port),
        listener(create_internal_app(runtime), settings.internal_port),
    ]
    loop = asyncio.get_running_loop()
    stopping: set[asyncio.Task[None]] = set()

    async def shutdown() -> None:
        await runtime.broker.shutdown(protocol.CLOSE_RESTART, "restart procesu")
        for server in servers:
            server.should_exit = True

    def stop() -> None:
        if not stopping:
            stopping.add(loop.create_task(shutdown()))

    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop)
    try:
        await asyncio.gather(*(server.serve() for server in servers))
    finally:
        await runtime.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    try:
        settings = Settings.from_environment()
    except SettingsError as error:
        raise SystemExit(f"konfiguracja usługi niepoprawna: {error}") from error
    asyncio.run(serve(Runtime.open(settings)))


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
