# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/service/readiness.py
# Responsibility:   Implements readiness.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola gotowości usługi.

Kontrakt gotowości: overview.md, rozdział „Kontrola stanu, metryki i trasy operacyjne”,
oraz platform.md, rozdział „Kontrakt gotowości i kontrole `doctor`”.

Każda kontrola ma limit czasu, a awaria zależności zamienia się w `ok=false`.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass

from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from nexus_chat.config import Settings
from nexus_chat.repository import health
from nexus_chat.runtime import Runtime

LOGGER = logging.getLogger("nexus_chat.readiness")
COMPONENT_ID = "chat"
CHECK_TIMEOUT_SECONDS = 5.0
UNREACHABLE = "unreachable"
DEPENDENCY_ERRORS = (OSError, TimeoutError, SQLAlchemyError)


@dataclass(frozen=True)
class Check:
    """`details` zawiera wyłącznie krótki kod przyczyny: bez ścieżek, adresów i treści wyjątków."""

    name: str
    ok: bool
    warning: bool = False
    details: str = ""


class CheckBody(BaseModel):
    name: str
    ok: bool
    warning: bool
    details: str


class ReadinessBody(BaseModel):
    status: str
    component: str
    environment: str
    version: str
    checks: list[CheckBody]


CheckFunction = Callable[[Runtime], Awaitable[Check]]


async def check_database(runtime: Runtime) -> Check:
    async with runtime.sessions() as session:
        await health.ping_database(session)
    return Check("database", True)


CHECKS: tuple[tuple[str, CheckFunction], ...] = (("database", check_database),)


async def _run_one(runtime: Runtime, name: str, function: CheckFunction) -> Check:
    try:
        return await asyncio.wait_for(function(runtime), CHECK_TIMEOUT_SECONDS)
    except DEPENDENCY_ERRORS as error:
        LOGGER.warning("kontrola %s nieudana: %s", name, type(error).__name__)
        return Check(name, False, details=UNREACHABLE)


async def run_checks(runtime: Runtime) -> list[Check]:
    """Funkcja wykonuje kontrole równolegle."""
    return list(await asyncio.gather(*(_run_one(runtime, name, fn) for name, fn in CHECKS)))


def build_report(settings: Settings, checks: Sequence[Check]) -> tuple[int, ReadinessBody]:
    """Status HTTP (503, gdy którakolwiek kontrola ma `ok=false`) i treść odpowiedzi."""
    healthy = all(check.ok for check in checks)
    body = ReadinessBody(
        status="ok" if healthy else "error",
        component=COMPONENT_ID,
        environment=settings.environment,
        version=settings.version,
        checks=[CheckBody(**vars(check)) for check in checks],
    )
    return (200 if healthy else 503), body

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
