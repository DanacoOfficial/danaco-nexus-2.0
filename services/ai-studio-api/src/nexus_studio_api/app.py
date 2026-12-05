# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-studio-api/src/nexus_studio_api/app.py
# Responsibility:   Implements app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Fabryka aplikacji FastAPI modułu studio."""

from fastapi import FastAPI

from .health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(title="Nexus Studio", docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(health_router)
    return app

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
