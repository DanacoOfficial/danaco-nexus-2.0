# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-workspace-api/src/nexus_workspace_domain/checks.py
# Responsibility:   Implements checks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole zależności wykorzystywane przez `/health/ready`."""

from __future__ import annotations

import math
from collections.abc import Awaitable, Callable

import psycopg


def database_check(url: str | None, timeout_seconds: float) -> Callable[[], Awaitable[bool]]:
    """Kontrola `database`: połączenie i `SELECT 1`; brak adresu bazy oznacza niepowodzenie."""

    async def check() -> bool:
        if not url:
            return False
        async with await psycopg.AsyncConnection.connect(
            url, connect_timeout=math.ceil(timeout_seconds)
        ) as connection:
            await connection.execute("SELECT 1")
        return True

    return check

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
