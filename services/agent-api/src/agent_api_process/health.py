# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-api/src/agent_api_process/health.py
# Responsibility:   Implements health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Trasy zdrowia procesu: `/health/live` (proces działa) i `/health/ready` (baza odpowiada)."""

import asyncio
import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

router = APIRouter(prefix="/health", tags=["health"])
LOGGER = logging.getLogger("agent_api_process.health")
#: Kontrola bazy kończy się porażką po tylu sekundach.
CHECK_TIMEOUT_SECONDS = 2.0


@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


async def _database_ready(request: Request) -> bool:
    try:
        async with asyncio.timeout(CHECK_TIMEOUT_SECONDS):
            async with request.app.state.database.session() as session:
                await session.execute(text("SELECT 1"))
    except Exception as error:  # noqa: BLE001 - każda porażka kontroli to stan „niegotowy”
        LOGGER.warning("baza agenta nie odpowiada: %s", type(error).__name__)
        return False
    return True


@router.get("/ready")
async def ready(request: Request) -> JSONResponse:
    database = await _database_ready(request)
    status = "ok" if database else "unavailable"
    body = {
        "status": status,
        "version": request.app.state.components.host.version,
        "checks": {"database": "ok" if database else "unavailable"},
    }
    return JSONResponse(body, status_code=200 if database else 503)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
