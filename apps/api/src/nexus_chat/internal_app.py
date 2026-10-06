"""Aplikacja FastAPI portu wewnętrznego (9351): `/api/chat/v1/internal/*` i `/metrics`."""

from collections.abc import Sequence

from fastapi import APIRouter, FastAPI

from nexus_chat import ports
from nexus_chat.app import new_app
from nexus_chat.routes import metrics
from nexus_chat.runtime import Runtime


def create_internal_app(runtime: Runtime, routers: Sequence[APIRouter] = ()) -> FastAPI:
    app = new_app(runtime, "Nexus Chat API (wewnętrzne)")
    app.include_router(metrics.router)
    for router in routers:
        app.include_router(router, prefix=ports.INTERNAL_PREFIX)
    return app
