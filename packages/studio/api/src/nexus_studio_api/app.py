"""Fabryka aplikacji FastAPI modułu studio."""

from fastapi import FastAPI

from .health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(title="Nexus Studio", docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(health_router)
    return app
