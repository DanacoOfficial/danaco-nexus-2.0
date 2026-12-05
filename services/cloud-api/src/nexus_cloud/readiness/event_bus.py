# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/readiness/event_bus.py
# Responsibility:   Implements event_bus.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole szyny zdarzeń: Valkey, wiek outboksu i opóźnienie grup składnika.

Konto Valkey składnika ma w ACL tylko odczyt grup swoich strumieni, więc strumienie martwych
wpisów nie są tu odczytywane; ich stan śledzi `doctor`.
"""

import time

from nexus_events.health import ERROR_SECONDS, WARNING_SECONDS
from nexus_events.monitoring import stream_group_state
from nexus_events.registry import default_registry
from nexus_events.relay import oldest_pending_seconds
from nexus_events.streams import stream_name

from nexus_cloud.metrics import COMPONENT
from nexus_cloud.readiness.report import Check
from nexus_cloud.runtime import Runtime


def _by_age(name: str, seconds: float) -> Check:
    """Funkcja ustawia `warning` powyżej progu ostrzeżenia i `ok=false` powyżej progu błędu (progi
    `doctor`)."""
    if seconds > ERROR_SECONDS:
        return Check(name, False, details="too_old")
    if seconds > WARNING_SECONDS:
        return Check(name, True, warning=True, details="aging")
    return Check(name, True)


async def check_valkey(runtime: Runtime) -> Check:
    await runtime.valkey.ping()
    return Check("event_bus", True)


async def check_outbox_age(runtime: Runtime) -> Check:
    async with runtime.sessions() as session:
        return _by_age("outbox_age", await oldest_pending_seconds(session))


async def check_group_lag(runtime: Runtime) -> Check:
    registry = default_registry()
    environment = runtime.settings.event_bus.environment
    now = time.time()
    lag = 0.0
    for group in registry.groups_of_component(COMPONENT):
        for owner in registry.streams_of_group(group):
            stream = stream_name(environment, owner)
            lag = max(lag, (await stream_group_state(runtime.valkey, stream, group, now))[1])
    return _by_age("group_lag", lag)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
