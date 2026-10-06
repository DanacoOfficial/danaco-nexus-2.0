"""Fabryka aplikacji FastAPI modułu video."""

from fastapi import FastAPI

from .health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(title="Nexus Video", docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(health_router)
    return app
