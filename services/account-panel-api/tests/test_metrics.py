# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/tests/test_metrics.py
# Responsibility:   Implements test_metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import httpx
from home_api.config import Settings
from home_api.main import create_app
from home_api.metrics import MetricsMiddleware, create_http_metrics, create_metrics_app
from starlette.applications import Starlette
from starlette.types import Message, Receive, Scope, Send


async def test_metrics_count_requests_by_status_class(settings: Settings) -> None:
    metrics = create_http_metrics(settings)
    app = create_app(settings, metrics=metrics)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:9200") as client:
        await client.get("/health/live")
        await client.get("/health/live", headers={"Via": "proxy"})
    body = await _scrape(create_metrics_app(metrics))
    assert 'nexus_home_http_requests_total{srodowisko="test",status_class="2xx"} 1.0' in body
    assert 'nexus_home_http_requests_total{srodowisko="test",status_class="4xx"} 1.0' in body
    assert "nexus_home_http_request_duration_seconds_count" in body


async def test_metrics_count_unhandled_errors_as_5xx(settings: Settings) -> None:
    metrics = create_http_metrics(settings)
    app = create_app(settings, metrics=metrics)

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:9200") as client:
        await client.get("/boom")
    body = await _scrape(create_metrics_app(metrics))
    assert 'status_class="5xx"} 1.0' in body


async def test_metrics_endpoint_uses_prometheus_format(settings: Settings) -> None:
    transport = httpx.ASGITransport(app=create_metrics_app(create_http_metrics(settings)))
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:9201") as client:
        response = await client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")


async def test_non_http_scope_is_not_measured(settings: Settings) -> None:
    metrics = create_http_metrics(settings)
    received: list[str] = []

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        received.append(scope["type"])

    async def receive() -> Message:
        return {"type": "lifespan.startup"}

    async def send(message: Message) -> None:
        return None

    await MetricsMiddleware(inner, metrics, lambda: 0.0)({"type": "lifespan"}, receive, send)
    assert received == ["lifespan"]
    assert "status_class" not in (await _scrape(create_metrics_app(metrics)))


async def _scrape(app: Starlette) -> str:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1:9201"
    ) as client:
        return (await client.get("/metrics")).text

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
