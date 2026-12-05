# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/test_factory.py
# Responsibility:   Implements test_factory.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from pathlib import Path

from api_helpers import client, make_settings, new_health, new_metrics
from nexus_builder_api.factory import (
    create_internal_app,
    create_listeners,
    create_public_app,
)
from nexus_builder_domain.settings import Role


async def test_public_app_does_not_expose_metrics() -> None:
    health, metrics = new_health(), new_metrics()
    async with client(create_public_app(health, metrics)) as http:
        response = await http.get("/metrics")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"


async def test_internal_app_exposes_request_metrics() -> None:
    health, metrics = new_health(), new_metrics()
    async with client(create_internal_app(health, metrics)) as http:
        await http.get("/health/live")
        await http.get("/nie-ma-takiej-trasy")
        body = (await http.get("/metrics")).text
    assert (
        "nexus_builder_http_requests_total"
        '{method="GET",route="/health/live",status_class="2xx"} 1.0'
        in body
    )
    assert 'route="unmatched",status_class="4xx"' in body
    assert "nexus_builder_http_requests_in_flight 1.0" in body
    assert "nexus_builder_http_request_duration_seconds_bucket" in body


def test_api_and_hosting_listen_on_http_and_internal_ports(tmp_path: Path) -> None:
    health, metrics = new_health(), new_metrics()
    for role in (Role.API, Role.HOSTING):
        listeners = create_listeners(make_settings(role, tmp_path), health, metrics)
        assert [listener.port for listener in listeners] == [19410, 19411]


def test_worker_listens_only_on_metrics_port(tmp_path: Path) -> None:
    health, metrics = new_health(), new_metrics()
    listeners = create_listeners(make_settings(Role.WORKER, tmp_path), health, metrics)
    assert [listener.port for listener in listeners] == [19411]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
