# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/internal_app.py
# Responsibility:   Implements internal_app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Aplikacja FastAPI portu wewnętrznego (9351): `/api/chat/v1/internal/*` i `/metrics`."""

from collections.abc import Sequence

from fastapi import APIRouter, FastAPI

from nexus_chat import ports
from nexus_chat.app import new_app
from nexus_chat.routes import internal_reports, internal_search, metrics
from nexus_chat.runtime import Runtime


def create_internal_app(runtime: Runtime, routers: Sequence[APIRouter] = ()) -> FastAPI:
    app = new_app(runtime, "Nexus Chat API (wewnętrzne)")
    app.include_router(metrics.router)
    for router in (internal_reports.router, internal_search.router, *routers):
        app.include_router(router, prefix=ports.INTERNAL_PREFIX)
    return app


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
