# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/health.py
# Responsibility:   Implements health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole gotowości `/health/ready` (kontrakt `platform.md`: kształt `Check`)."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any

from alembic.config import Config
from alembic.script import ScriptDirectory
from alembic.util.exc import CommandError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from nexus_billing.config import COMPONENT, Settings
from nexus_billing.db import ping

DATABASE_ERRORS = (SQLAlchemyError, OSError, CommandError)


class Kind(StrEnum):
    LIGHT = "light"
    HEAVY = "heavy"


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    warning: bool = False
    details: str = ""


Check = Callable[[Settings, AsyncEngine], Awaitable[CheckResult]]


async def check_database(settings: Settings, engine: AsyncEngine) -> CheckResult:
    try:
        await ping(engine)
    except (
        DATABASE_ERRORS
    ):  # Treść wyjątku może zawierać adres i ścieżki, więc nie trafia do odpowiedzi.
        return CheckResult("database", False, details="Baza nie odpowiada.")
    return CheckResult("database", True)


async def check_secrets(settings: Settings, engine: AsyncEngine) -> CheckResult:
    missing = [
        name
        for name in settings.required_secrets
        if (path := settings.secret_path(name)) is None or not path.is_file()
    ]
    if missing:
        return CheckResult("secrets", False, details=f"Brakuje sekretów: {', '.join(missing)}.")
    return CheckResult("secrets", True)


async def check_database_role(settings: Settings, engine: AsyncEngine) -> CheckResult:
    query = text(
        "SELECT rolsuper OR rolcreatedb OR rolcreaterole FROM pg_roles WHERE rolname = current_user"
    )
    try:
        async with engine.connect() as connection:
            privileged = (await connection.execute(query)).scalar_one()
    except DATABASE_ERRORS:
        return CheckResult("database_role", False, details="Nie udało się odczytać roli bazy.")
    if privileged:
        return CheckResult("database_role", False, details="Rola aplikacji ma zbędne uprawnienia.")
    return CheckResult("database_role", True)


def migrations_head(settings: Settings) -> str | None:
    config = Config(str(settings.migrations_directory / "alembic.ini"))
    return ScriptDirectory.from_config(config).get_current_head()


async def check_migrations(settings: Settings, engine: AsyncEngine) -> CheckResult:
    try:
        head = await asyncio.to_thread(migrations_head, settings)
        async with engine.connect() as connection:
            row = (
                await connection.execute(text("SELECT version_num FROM alembic_version"))
            ).first()
    except DATABASE_ERRORS:
        return CheckResult("migrations", False, details="Nie udało się sprawdzić wersji schematu.")
    if row is None or row.version_num != head:
        return CheckResult(
            "migrations", False, details="Schemat bazy nie jest na najnowszej wersji."
        )
    return CheckResult("migrations", True)


LIGHT_CHECKS: tuple[Check, ...] = (check_database, check_secrets, check_migrations)
HEAVY_CHECKS: tuple[Check, ...] = (*LIGHT_CHECKS, check_database_role)


async def run_checks(
    settings: Settings, engine: AsyncEngine, kind: Kind, extra_heavy: Sequence[Check] = ()
) -> dict[str, Any]:
    """Kontrole lekkie albo ciężkie; `extra_heavy` dokłada kontrole składnika tylko w trybie
    ciężkim."""
    checks = (*HEAVY_CHECKS, *extra_heavy) if kind is Kind.HEAVY else LIGHT_CHECKS
    results = [await check(settings, engine) for check in checks]
    return {
        "status": "ok" if all(result.ok for result in results) else "error",
        "component": COMPONENT,
        "environment": settings.environment,
        "version": settings.version,
        "checks": [asdict(result) for result in results],
    }

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
