# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/api/test_health.py
# Responsibility:   Implements test_health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy `/health/live` i `/health/ready`: 200 przy sprawnej bazie, 503 przy niedostępnej."""

from collections.abc import AsyncIterator

import httpx
import pytest

from nexus_chat.app import create_api_app
from nexus_chat.runtime import Runtime
from support.runtime_factory import answering_runtime, unreachable_runtime


async def _get(runtime: Runtime, path: str) -> httpx.Response:
    transport = httpx.ASGITransport(app=create_api_app(runtime))
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
        return await client.get(path)


@pytest.fixture
async def stopped_database() -> AsyncIterator[Runtime]:
    runtime = unreachable_runtime()
    yield runtime
    await runtime.close()


async def test_live_returns_200() -> None:
    response = await _get(answering_runtime(), "/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_ready_returns_200_when_database_answers() -> None:
    response = await _get(answering_runtime(), "/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["component"] == "chat"
    assert body["version"] == "1.2.3"
    assert body["checks"] == [{"name": "database", "ok": True, "warning": False, "details": ""}]


async def test_ready_returns_503_when_database_is_stopped(stopped_database: Runtime) -> None:
    response = await _get(stopped_database, "/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "error"
    assert body["checks"][0]["ok"] is False
    assert body["checks"][0]["details"] == "unreachable"


async def test_live_stays_200_when_database_is_stopped(stopped_database: Runtime) -> None:
    response = await _get(stopped_database, "/health/live")
    assert response.status_code == 200


async def test_unknown_route_returns_404() -> None:
    response = await _get(answering_runtime(), "/docs")
    assert response.status_code == 404

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
