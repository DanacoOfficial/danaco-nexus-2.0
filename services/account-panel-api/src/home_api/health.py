# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/src/home_api/health.py
# Responsibility:   Implements health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import logging
from enum import StrEnum
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from home_api.config import COMPONENT_ID, Settings

logger = logging.getLogger(__name__)

PROXY_HEADERS = ("x-forwarded-for", "forwarded", "via")


class CheckKind(StrEnum):
    LIGHT = "lekka"
    HEAVY = "ciezka"


class LiveResponse(BaseModel):
    status: str


class CheckResult(BaseModel):
    nazwa: str
    ok: bool
    ostrzezenie: bool = False
    szczegoly: str = ""


class ReadyResponse(BaseModel):
    status: str
    skladnik: str
    srodowisko: str
    wersja: str
    kontrole: list[CheckResult]


def reject_proxied_request(request: Request) -> None:
    """Trasy /health/* są tylko dla pętli zwrotnej; nagłówek proxy oznacza ruch z zewnątrz."""
    if any(header in request.headers for header in PROXY_HEADERS):
        raise HTTPException(status_code=403)


def check_configuration() -> CheckResult:
    return CheckResult(nazwa="configuration", ok=True, szczegoly="Konfiguracja wczytana.")


async def check_database(engine: AsyncEngine | None) -> CheckResult:
    if engine is None:
        return CheckResult(
            nazwa="database",
            ok=True,
            ostrzezenie=True,
            szczegoly="Baza danych nie jest skonfigurowana.",
        )
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Kontrola bazy danych nie powiodła się")
        return CheckResult(nazwa="database", ok=False, szczegoly="Baza danych nie odpowiada.")
    return CheckResult(nazwa="database", ok=True, szczegoly="Połączenie z bazą działa.")


def create_health_router(settings: Settings, engine: AsyncEngine | None) -> APIRouter:
    router = APIRouter(
        prefix="/health",
        dependencies=[Depends(reject_proxied_request)],
        include_in_schema=False,
    )

    @router.get("/live")
    async def live() -> LiveResponse:
        return LiveResponse(status="ok")

    @router.get("/ready")
    async def ready(
        response: Response,
        kind: Annotated[CheckKind, Query(alias="rodzaj")] = CheckKind.LIGHT,
    ) -> ReadyResponse:
        checks = [check_configuration()]
        if kind is CheckKind.HEAVY:
            checks.append(await check_database(engine))
        healthy = all(check.ok for check in checks)
        response.status_code = 200 if healthy else 503
        return ReadyResponse(
            status="ok" if healthy else "error",
            skladnik=COMPONENT_ID,
            srodowisko=settings.environment.value,
            wersja=settings.version,
            kontrole=checks,
        )

    return router

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
