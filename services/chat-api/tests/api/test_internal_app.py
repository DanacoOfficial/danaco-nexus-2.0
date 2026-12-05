# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/api/test_internal_app.py
# Responsibility:   Implements test_internal_app.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Aplikacja portu wewnętrznego: `/metrics` i trasy pod prefiksem `/api/chat/v1/internal`."""

import httpx
from fastapi import APIRouter

from nexus_chat.app import create_api_app
from nexus_chat.internal_app import create_internal_app
from support.runtime_factory import answering_runtime

router = APIRouter()


@router.get("/ping")
async def ping() -> dict[str, str]:
    return {"status": "ok"}


def _client(app: httpx.ASGITransport) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=app, base_url="http://127.0.0.1")


async def test_metrics_count_requests_of_both_applications() -> None:
    runtime = answering_runtime()
    async with _client(httpx.ASGITransport(app=create_api_app(runtime))) as api:
        await api.get("/health/live")
    internal = httpx.ASGITransport(app=create_internal_app(runtime, routers=[router]))
    async with _client(internal) as client:
        response = await client.get("/metrics")
    assert response.status_code == 200
    assert 'nexus_chat_http_requests_total{environment="test",status_class="2xx"} 1.0' in response.text


async def test_internal_routes_use_internal_prefix() -> None:
    app = create_internal_app(answering_runtime(), routers=[router])
    async with _client(httpx.ASGITransport(app=app)) as client:
        assert (await client.get("/api/chat/v1/internal/ping")).status_code == 200
        assert (await client.get("/ping")).status_code == 404

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
