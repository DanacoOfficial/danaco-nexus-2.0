# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-api/src/agent_api_process/main.py
# Responsibility:   Implements main.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Punkt wejścia polecenia `nexus-agent-api`: budowa zależności i dwa nasłuchy HTTP na 127.0.0.1.

Jedna pętla zdarzeń obsługuje API (`DANACO_NEXUS_2_AGENT_API_PORT`) i metryki
(`DANACO_NEXUS_2_AGENT_METRICS_PORT`); sygnały zatrzymują oba nasłuchy naraz.
"""

import asyncio
import logging
import signal
import sys
from collections.abc import Iterator
from contextlib import contextmanager

import uvicorn
from nexus_agent.account_services import default_account_services
from nexus_agent.config import Settings, get_settings
from nexus_agent.db import Database
from nexus_agent.events import EventBus
from nexus_agent.knowledge import KnowledgeBase
from nexus_agent.logging_setup import configure_logging
from nexus_agent.storage import FileStorage
from starlette.types import ASGIApp

from agent_api_process.access import OidcAccessPolicy, build_verifier
from agent_api_process.app import Components, create_app, create_internal_app
from agent_api_process.config import LISTEN_HOST, HostSettings, SettingsError
from agent_api_process.metrics import ApiMetrics

LOGGER = logging.getLogger("agent_api_process.main")


def build_components(host: HostSettings, settings: Settings) -> Components:
    """Funkcja tworzy zależności tras z ustawień procesu i modułu agent."""
    return Components(
        host=host,
        metrics=ApiMetrics.create(host.version, host.commit, host.environment),
        settings=settings,
        database=Database(settings.database_url),
        events=EventBus(settings.redis_url),
        services=default_account_services(settings),
        storage=FileStorage(settings.files_dir),
        access=OidcAccessPolicy(build_verifier(host)),
        knowledge=KnowledgeBase(
            settings.qdrant_url,
            settings.qdrant_collection,
            settings.embedding_model,
            settings.cache_dir,
        ),
    )


class _Listener(uvicorn.Server):
    """Sygnały obsługuje proces (jedna pętla, dwa nasłuchy), więc serwer nie przechwytuje ich sam."""

    @contextmanager
    def capture_signals(self) -> Iterator[None]:
        yield


def _listener(app: ASGIApp, port: int) -> uvicorn.Server:
    config = uvicorn.Config(app, host=LISTEN_HOST, port=port, log_level="warning", access_log=False)
    return _Listener(config)


async def serve(components: Components) -> None:
    """Funkcja uruchamia nasłuch API i nasłuch metryk do sygnału SIGINT albo SIGTERM."""
    host = components.host
    metrics = components.metrics or ApiMetrics.create(host.version, host.commit, host.environment)
    servers = [
        _listener(create_app(components), host.api_port),
        _listener(create_internal_app(components, metrics), host.metrics_port),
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
        await components.database.close()


def main() -> None:
    try:
        host = HostSettings.from_environment()
    except SettingsError as error:
        print(f"nexus-agent-api: konfiguracja: {error}", file=sys.stderr)
        raise SystemExit(2) from error
    settings = get_settings()
    configure_logging(settings.logs_dir, "api")
    LOGGER.info(
        "nasłuch %s:%d, metryki :%d, wersja %s",
        LISTEN_HOST,
        host.api_port,
        host.metrics_port,
        host.version,
    )
    asyncio.run(serve(build_components(host, settings)))


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
