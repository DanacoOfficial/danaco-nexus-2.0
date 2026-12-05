# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/internal/metrics.py
# Responsibility:   Implements metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`GET /metrics` na porcie wewnętrznym: format Prometheus, bez uwierzytelnienia (poza Caddy)."""

import logging

from fastapi import APIRouter, Request, Response
from nexus_events.monitoring import refresh_group_metrics
from nexus_events.registry import default_registry
from nexus_events.relay import oldest_pending_seconds
from nexus_events.streams import stream_name
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from nexus_cloud.metrics import COMPONENT
from nexus_cloud.runtime import Runtime

LOGGER = logging.getLogger("nexus_cloud.metrics")
router = APIRouter()


async def refresh_bus_gauges(runtime: Runtime) -> None:
    """Wskaźniki stanu szyny liczone przy odczycie; awaria zależności nie psuje odczytu metryk."""
    bus = runtime.metrics.bus
    try:
        async with runtime.sessions() as session:
            bus.set_outbox_oldest(await oldest_pending_seconds(session))
        registry = default_registry()
        environment = runtime.settings.event_bus.environment
        for group in registry.groups_of_component(COMPONENT):
            streams = tuple(stream_name(environment, o) for o in registry.streams_of_group(group))
            await refresh_group_metrics(runtime.valkey, bus, group, streams)
    except Exception as error:  # noqa: BLE001 - odczyt metryk ma przetrwać awarię zależności
        LOGGER.warning("odświeżenie wskaźników szyny nieudane: %s", type(error).__name__)


@router.get("/metrics")
async def metrics(request: Request) -> Response:
    runtime: Runtime = request.app.state.runtime
    await refresh_bus_gauges(runtime)
    return Response(generate_latest(runtime.metrics.registry), media_type=CONTENT_TYPE_LATEST)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
