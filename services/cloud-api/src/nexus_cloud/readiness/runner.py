# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/readiness/runner.py
# Responsibility:   Implements runner.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wykonanie kontroli gotowości: każda z limitem czasu, a awaria zamienia się w `ok=false`."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from enum import StrEnum

from nexus_cloud.readiness import dependencies, event_bus, storage_probe
from nexus_cloud.readiness.report import Check
from nexus_cloud.runtime import Runtime

LOGGER = logging.getLogger("nexus_cloud.readiness")
CHECK_TIMEOUT_SECONDS = 5.0
HEAVY_CHECK_TIMEOUT_SECONDS = 15.0
UNREACHABLE = "unreachable"

CheckFunction = Callable[[Runtime], Awaitable[Check]]

LIGHT_CHECKS: tuple[tuple[str, CheckFunction], ...] = (
    ("database", dependencies.check_database),
    ("nextcloud", dependencies.check_nextcloud),
    ("jwks", dependencies.check_jwks),
    ("event_bus", event_bus.check_valkey),
    ("clamd", dependencies.check_clamd),
    ("outbox_age", event_bus.check_outbox_age),
    ("group_lag", event_bus.check_group_lag),
)
HEAVY_CHECKS: tuple[tuple[str, CheckFunction], ...] = (
    (storage_probe.NAME, storage_probe.check_storage_probe),
)


class Kind(StrEnum):
    LIGHT = "light"
    HEAVY = "heavy"


async def _run_one(runtime: Runtime, name: str, function: CheckFunction, timeout: float) -> Check:
    try:
        return await asyncio.wait_for(function(runtime), timeout)
    except Exception as error:  # noqa: BLE001 - każda awaria zależności to brak gotowości
        LOGGER.warning("kontrola %s nieudana: %s", name, type(error).__name__)
        return Check(name, False, details=UNREACHABLE)


async def run_checks(runtime: Runtime, kind: Kind) -> list[Check]:
    """Funkcja wykonuje kontrole lekkie zawsze, a ciężkie dodatkowo dla `heavy`. Kontrole biegną
    równolegle."""
    selected = [(name, function, CHECK_TIMEOUT_SECONDS) for name, function in LIGHT_CHECKS]
    if kind is Kind.HEAVY:
        selected += [(n, f, HEAVY_CHECK_TIMEOUT_SECONDS) for n, f in HEAVY_CHECKS]
    return list(await asyncio.gather(*(_run_one(runtime, *entry) for entry in selected)))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
