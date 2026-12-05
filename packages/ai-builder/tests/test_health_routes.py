# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/test_health_routes.py
# Responsibility:   Implements test_health_routes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from collections.abc import Callable

import pytest
from api_helpers import client, new_health, new_metrics
from fastapi import FastAPI
from nexus_builder_api.factory import create_internal_app, create_public_app


async def _failing() -> None:
    raise ConnectionError


async def _working() -> None:
    return None


@pytest.mark.parametrize("method", ["GET", "HEAD"])
async def test_live_answers_without_dependencies(method: str) -> None:
    health, metrics = new_health(), new_metrics()
    health.register("database", _failing)
    async with client(create_public_app(health, metrics)) as http:
        response = await http.request(method, "/health/live")
    assert response.status_code == 200


@pytest.mark.parametrize("method", ["GET", "HEAD"])
async def test_ready_is_200_when_every_check_passes(method: str) -> None:
    health, metrics = new_health(), new_metrics()
    health.register("database", _working)
    await health.refresh()
    async with client(create_public_app(health, metrics)) as http:
        response = await http.request(method, "/health/ready")
    assert response.status_code == 200


async def test_ready_is_503_and_names_failed_checks() -> None:
    health, metrics = new_health(), new_metrics()
    health.register("database", _working)
    health.register("valkey", _failing)
    await health.refresh()
    async with client(create_internal_app(health, metrics)) as http:
        response = await http.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "failed": ["valkey"]}


@pytest.mark.parametrize("path", ["/health/live", "/health/ready"])
async def test_health_answers_with_status_body(path: str) -> None:
    health, metrics = new_health(), new_metrics()
    health.register("database", _working)
    await health.refresh()
    async with client(create_public_app(health, metrics)) as http:
        response = await http.get(path)
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("factory", [create_public_app, create_internal_app])
def test_health_and_metrics_routes_stay_out_of_openapi(factory: Callable[..., FastAPI]) -> None:
    app = factory(new_health(), new_metrics())
    assert not any(path.startswith(("/health", "/metrics")) for path in app.openapi()["paths"])

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
