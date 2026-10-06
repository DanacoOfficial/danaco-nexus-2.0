"""Aplikacja FastAPI portu API (9350): `/health/*`."""

from fastapi import FastAPI

from nexus_chat.routes import health
from nexus_chat.runtime import Runtime


def create_api_app(runtime: Runtime) -> FastAPI:
    """Bez `/docs` i `/openapi.json`: opis kontraktu powstaje w pliku, a trasy spoza kontraktu
    odpowiadają 404."""
    app = FastAPI(
        title="Nexus Chat API",
        version=runtime.settings.version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.runtime = runtime
    app.include_router(health.router)
    return app
