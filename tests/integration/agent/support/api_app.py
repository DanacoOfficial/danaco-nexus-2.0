# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/support/api_app.py
# Responsibility:   Implements api_app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Aplikacja HTTP z trasami agenta i uwierzytelnieniem po nagłówku — wyłącznie dla testów tras."""

from __future__ import annotations

import uuid

from fastapi import FastAPI, HTTPException, Request, status
from nexus_agent.account_services import AccountServices
from nexus_agent.config import Settings
from nexus_agent.db import Database
from nexus_agent.events import EventBus
from nexus_agent_api import routing
from nexus_agent_api.access import Principal

OWNER_HEADER = "X-Test-Owner"
CLIENT_HEADER = "X-Test-Client"


class HeaderAccessPolicy:
    """Wywołujący to konto z nagłówka ``X-Test-Owner``; bez nagłówka odmowa 401."""

    async def authenticate(self, request: Request, scopes: tuple[str, ...]) -> Principal:
        raw = request.headers.get(OWNER_HEADER)
        if not raw:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Brak uwierzytelnienia.")
        return Principal(uuid.UUID(raw), client=request.headers.get(CLIENT_HEADER, ""))


def build_app(settings: Settings, database: Database, services: AccountServices) -> FastAPI:
    """Funkcja tworzy aplikację z routerami rozmów, przebiegów i poleceń oraz stanem wymaganym przez
    trasy."""
    app = FastAPI()
    app.state.settings = settings
    app.state.database = database
    app.state.account_services = services
    app.state.access = HeaderAccessPolicy()
    app.state.events = EventBus("")
    for router in routing.ROUTERS:
        app.include_router(router, prefix=routing.API_PREFIX)
    return app

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
