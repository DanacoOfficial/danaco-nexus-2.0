# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/checks.py
# Responsibility:   Implements checks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole zależności procesów: baza, Valkey, JWKS i magazyn blobów."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import httpx
import psycopg
from nexus_builder_domain.health import Check, HealthRegistry
from nexus_builder_domain.settings import Role, Settings, SettingsError
from valkey.asyncio import Valkey

CONNECT_TIMEOUT_SECONDS = 2


def database_check(url: str) -> Check:
    async def check() -> None:
        async with await psycopg.AsyncConnection.connect(
            url, connect_timeout=CONNECT_TIMEOUT_SECONDS
        ) as connection:
            await connection.execute("SELECT 1")

    return check


def valkey_check(url: str) -> Check:
    async def check() -> None:
        client = Valkey.from_url(url, socket_connect_timeout=CONNECT_TIMEOUT_SECONDS)
        try:
            await client.ping()
        finally:
            await client.aclose()

    return check


def jwks_check(url: str, transport: httpx.AsyncBaseTransport | None = None) -> Check:
    async def check() -> None:
        async with httpx.AsyncClient(
            timeout=CONNECT_TIMEOUT_SECONDS, transport=transport
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            if not response.json().get("keys"):
                raise ValueError("JWKS bez kluczy")

    return check


def blob_store_writable_check(path: Path) -> Check:
    async def check() -> None:
        with tempfile.NamedTemporaryFile(dir=path, prefix=".health-"):
            pass

    return check


def blob_store_readable_check(path: Path) -> Check:
    async def check() -> None:
        if not path.is_dir() or not os.access(path, os.R_OK | os.X_OK):
            raise PermissionError("magazyn blobów nieczytelny")

    return check


def _need(value: str | None, name: str) -> str:
    if not value:
        raise SettingsError(f"Brak ustawienia {name} wymaganego przez proces.")
    return value


def register_checks(settings: Settings, health: HealthRegistry) -> None:
    """Zestaw kontroli według roli procesu (rozdziały „Repozytorium i moduły” oraz „Obserwowalność” architektury modułu)."""
    health.register("database", database_check(_need(settings.database_url, "baza danych")))
    health.register("valkey", valkey_check(_need(settings.valkey_url, "Valkey")))
    if settings.role is Role.API:
        health.register("jwks", jwks_check(_need(settings.jwks_url, "DANACO_NEXUS_2_BUILDER_JWKS_URL")))
        health.register("blob_store", blob_store_writable_check(settings.blob_store_path))
    elif settings.role is Role.HOSTING:
        health.register("blob_store", blob_store_readable_check(settings.blob_store_path))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
