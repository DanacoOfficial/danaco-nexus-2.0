# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/src/nexus_identity/checks.py
# Responsibility:   Implements checks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole zależności procesów: baza danych, Valkey i stan migracji."""

from __future__ import annotations

import psycopg
from valkey.asyncio import Valkey

from .config import Settings
from .database import SCHEMA
from .health import Check, CheckKind, HealthRegistry

CONNECT_TIMEOUT_SECONDS = 2
VERSION_QUERY = f"SELECT version_num FROM {SCHEMA}.alembic_version"  # noqa: S608 - stała schematu


def database_check(conninfo: str) -> Check:
    async def check() -> None:
        async with await psycopg.AsyncConnection.connect(
            conninfo, connect_timeout=CONNECT_TIMEOUT_SECONDS
        ) as connection:
            await connection.execute("SELECT 1")

    return check


def migrations_check(conninfo: str) -> Check:
    async def check() -> None:
        async with await psycopg.AsyncConnection.connect(
            conninfo, connect_timeout=CONNECT_TIMEOUT_SECONDS
        ) as connection:
            cursor = await connection.execute(VERSION_QUERY)
            if await cursor.fetchone() is None:
                raise LookupError("schemat bez zastosowanej migracji")

    return check


def valkey_check(url: str, password: str | None) -> Check:
    async def check() -> None:
        client = Valkey.from_url(
            url, password=password, socket_connect_timeout=CONNECT_TIMEOUT_SECONDS
        )
        try:
            await client.ping()
        finally:
            await client.aclose()

    return check


def register_checks(settings: Settings, health: HealthRegistry) -> None:
    """Funkcja rejestruje zestaw kontroli wspólny dla wszystkich ról procesu."""
    health.register("database", database_check(settings.database_conninfo))
    health.register("valkey", valkey_check(settings.valkey_url, settings.valkey_password))
    health.register("migrations", migrations_check(settings.database_conninfo), CheckKind.HEAVY)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
