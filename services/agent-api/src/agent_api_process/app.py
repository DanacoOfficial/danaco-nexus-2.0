# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-api/src/agent_api_process/app.py
# Responsibility:   Implements app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Aplikacja FastAPI procesu: trasy pakietu `nexus_agent_api` pod `/api/agent/v1` i `/health/*`."""

from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI
from nexus_agent.account_services import AccountServices
from nexus_agent.config import Settings
from nexus_agent.db import Database
from nexus_agent.events import EventBus
from nexus_agent.storage import FileStorage
from nexus_agent_api import routing
from nexus_agent_api.access import AccessPolicy

from agent_api_process import health
from agent_api_process.config import HostSettings
from agent_api_process.errors import install_error_handlers
from agent_api_process.request_context import RequestIdMiddleware


@dataclass(frozen=True)
class Components:
    """Klasa przechowuje zależności tras, które proces tworzy raz przy starcie."""

    host: HostSettings
    settings: Settings
    database: Database
    events: EventBus
    services: AccountServices
    storage: FileStorage
    access: AccessPolicy
    #: Baza wiedzy (Qdrant) używana przy usuwaniu rozmowy; `None` wyłącza sprzątanie wiedzy.
    knowledge: Any = None


def create_app(components: Components) -> FastAPI:
    """Bez `/docs` i `/openapi.json`: kontrakt opisuje plik w `contracts/schemas/agent`."""
    app = FastAPI(
        title="Nexus Agent API",
        version=components.host.version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.components = components
    app.state.settings = components.settings
    app.state.database = components.database
    app.state.events = components.events
    app.state.account_services = components.services
    app.state.storage = components.storage
    app.state.access = components.access
    app.state.knowledge = components.knowledge
    install_error_handlers(app)
    app.add_middleware(RequestIdMiddleware)
    app.include_router(health.router)
    for router in routing.ROUTERS:
        app.include_router(router, prefix=routing.API_PREFIX)
    return app


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
