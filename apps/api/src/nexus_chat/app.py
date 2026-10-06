"""Aplikacja FastAPI portu API (9350): `/api/chat/v1/*` i `/health/*`."""

from collections.abc import Sequence

from fastapi import APIRouter, FastAPI

from nexus_chat import ports
from nexus_chat.errors import install_error_handlers
from nexus_chat.http_metrics import HttpMetricsMiddleware
from nexus_chat.request_context import RequestIdMiddleware
from nexus_chat.routes import health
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
    for router in routers:
        app.include_router(router, prefix=ports.API_PREFIX)
    return app
