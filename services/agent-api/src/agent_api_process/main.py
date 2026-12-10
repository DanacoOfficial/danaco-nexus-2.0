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

"""Punkt wejścia polecenia `nexus-agent-api`: budowa zależności i nasłuch HTTP na 127.0.0.1."""

import logging
import sys

import uvicorn
from nexus_agent.account_services import default_account_services
from nexus_agent.config import Settings, get_settings
from nexus_agent.db import Database
from nexus_agent.events import EventBus
from nexus_agent.knowledge import KnowledgeBase
from nexus_agent.logging_setup import configure_logging
from nexus_agent.storage import FileStorage

from agent_api_process.access import OidcAccessPolicy, build_verifier
from agent_api_process.app import Components, create_app
from agent_api_process.config import LISTEN_HOST, HostSettings, SettingsError

LOGGER = logging.getLogger("agent_api_process.main")


def build_components(host: HostSettings, settings: Settings) -> Components:
    """Funkcja tworzy zależności tras z ustawień procesu i modułu agent."""
    return Components(
        host=host,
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


def main() -> None:
    try:
        host = HostSettings.from_environment()
    except SettingsError as error:
        print(f"nexus-agent-api: konfiguracja: {error}", file=sys.stderr)
        raise SystemExit(2) from error
    settings = get_settings()
    configure_logging(settings.logs_dir, "api")
    app = create_app(build_components(host, settings))
    LOGGER.info("nasłuch %s:%d, wersja %s", LISTEN_HOST, host.api_port, host.version)
    uvicorn.run(app, host=LISTEN_HOST, port=host.api_port, log_level="warning", access_log=False)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
