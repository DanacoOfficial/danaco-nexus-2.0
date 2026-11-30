# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Fabryka aplikacji FastAPI modułu studio."""

from fastapi import FastAPI

from .health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(title="Nexus Studio", docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(health_router)
    return app
