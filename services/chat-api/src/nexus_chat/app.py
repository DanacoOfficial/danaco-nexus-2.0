# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/app.py
# Responsibility:   Implements app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Aplikacja FastAPI portu API (9350): `/api/chat/v1/*` i `/health/*`."""

from collections.abc import Sequence

from fastapi import APIRouter, FastAPI

from nexus_chat import ports
from nexus_chat.errors import install_error_handlers
from nexus_chat.http_metrics import HttpMetricsMiddleware
from nexus_chat.request_context import RequestIdMiddleware
from nexus_chat.routes import conversations, health, messages, premium, privacy, socket
from nexus_chat.runtime import Runtime


def new_app(runtime: Runtime, title: str) -> FastAPI:
    """Bez `/docs` i `/openapi.json`: opis kontraktu powstaje w pliku, a trasy spoza kontraktu
    odpowiadają 404."""
    app = FastAPI(
        title=title,
        version=runtime.settings.version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.runtime = runtime
    install_error_handlers(app)
    app.add_middleware(HttpMetricsMiddleware, metrics=runtime.metrics)
    app.add_middleware(RequestIdMiddleware)
    return app


def create_api_app(runtime: Runtime, routers: Sequence[APIRouter] = ()) -> FastAPI:
    app = new_app(runtime, "Nexus Chat API")
    app.include_router(health.router)
    for router in (
        conversations.router,
        messages.router,
        privacy.router,
        premium.router,
        socket.router,
        *routers,
    ):
        app.include_router(router, prefix=ports.API_PREFIX)
    return app


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
