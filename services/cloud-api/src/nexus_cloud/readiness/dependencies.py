# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/readiness/dependencies.py
# Responsibility:   Implements dependencies.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole zależności procesowych: PostgreSQL, Nextcloud, JWKS i demon ClamAV."""

import asyncio
from typing import Any

import sqlalchemy as sa
from nexus_api_contracts.http_transport import get_json

from nexus_cloud.readiness.report import Check
from nexus_cloud.runtime import Runtime
from nexus_cloud.scanning import clamd

UNREACHABLE = "unreachable"
INVALID_RESPONSE = "invalid_response"


async def check_database(runtime: Runtime) -> Check:
    async with runtime.sessions() as session:
        await session.execute(sa.text("SELECT 1"))
    return Check("database", True)


async def check_nextcloud(runtime: Runtime) -> Check:
    """`status.php` musi zgłaszać zainstalowaną instancję poza trybem serwisowym."""
    response = await runtime.http.get(f"{runtime.settings.nextcloud_url}/status.php")
    status: Any = response.json() if response.status_code == 200 else {}
    if status.get("installed") is not True:
        return Check("nextcloud", False, details="not_installed")
    if status.get("maintenance") is not False:
        return Check("nextcloud", False, details="maintenance")
    return Check("nextcloud", True)


async def check_jwks(runtime: Runtime) -> Check:
    document = await asyncio.to_thread(get_json, runtime.settings.jwks_url)
    keys = document.get("keys")
    if not isinstance(keys, list) or not keys:
        return Check("jwks", False, details=INVALID_RESPONSE)
    return Check("jwks", True)


async def check_clamd(runtime: Runtime) -> Check:
    """Skaner niedostępny to brak gotowości: zapisy plików są odrzucane (fail-closed)."""
    if await clamd.ping(runtime.settings.clamd_socket):
        return Check("clamd", True)
    return Check("clamd", False, details=UNREACHABLE)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
