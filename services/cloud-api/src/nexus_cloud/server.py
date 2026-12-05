# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/server.py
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

from nexus_cloud.app import create_api_app, create_internal_app
from nexus_cloud.runtime import Runtime
from nexus_cloud.settings import LISTEN_HOST, Settings, SettingsError

LOGGER = logging.getLogger("nexus_cloud.server")


class _Listener(uvicorn.Server):
    """Sygnały obsługuje proces (jedna pętla, dwa nasłuchy), więc serwer nie przechwytuje ich sam."""

    @contextmanager
    def capture_signals(self) -> Iterator[None]:
        yield


def _server(app: ASGIApp, port: int) -> uvicorn.Server:
    config = uvicorn.Config(app, host=LISTEN_HOST, port=port, log_level="warning", access_log=False)
    return _Listener(config)


async def serve(runtime: Runtime) -> None:
    settings = runtime.settings
    servers = [
        _server(create_api_app(runtime), settings.api_port),
        _server(create_internal_app(runtime), settings.internal_port),
    ]
    loop = asyncio.get_running_loop()

    def stop() -> None:
        for server in servers:
            server.should_exit = True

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
