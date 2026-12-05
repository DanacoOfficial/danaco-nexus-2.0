# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-workspace-api/src/workspace_api/server.py
# Responsibility:   Implements server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uruchomienie procesu: API na porcie HTTP i `/metrics` na porcie wewnętrznym."""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Iterator

import uvicorn
from fastapi import FastAPI
from nexus_workspace_api.app import create_app, create_readiness
from nexus_workspace_api.metrics import Metrics
from nexus_workspace_domain.settings import Settings


class MetricsServer(uvicorn.Server):
    """Serwer pomocniczy; sygnały przechwytuje serwer główny, który następnie go zatrzymuje."""

    @contextlib.contextmanager
    def capture_signals(self) -> Iterator[None]:
        yield


def _config(app: FastAPI, host: str, port: int) -> uvicorn.Config:
    return uvicorn.Config(app, host=host, port=port, access_log=False, log_level="info")


async def serve(settings: Settings) -> None:
    metrics = Metrics()
    readiness = create_readiness(settings, metrics)
    api = uvicorn.Server(
        _config(create_app(metrics, readiness), settings.http_host, settings.http_port)
    )
    internal = MetricsServer(_config(metrics.asgi_app(), settings.http_host, settings.metrics_port))
    internal_task = asyncio.create_task(internal.serve())
    try:
        await api.serve()
    finally:
        internal.should_exit = True
        await internal_task


def main() -> None:
    asyncio.run(serve(Settings()))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
