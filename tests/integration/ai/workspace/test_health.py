# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/workspace/test_health.py
# Responsibility:   Implements test_health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Punkty zdrowia modułu workspace: live, ready, trasy nieistniejące i metryki."""

from __future__ import annotations

import asyncio
import time

import httpx
import pytest
from nexus_workspace_api.app import create_app, create_readiness
from nexus_workspace_api.metrics import Metrics
from nexus_workspace_domain.settings import Settings
from workspace_api.server import serve

from .conftest import Cluster, free_port

CACHE_SECONDS = 0.5


def _settings(url: str | None, **overrides: object) -> Settings:
    return Settings(database_url=url, ready_cache_seconds=CACHE_SECONDS, **overrides)  # type: ignore[arg-type]


def _client(settings: Settings, metrics: Metrics | None = None) -> httpx.AsyncClient:
    metrics = metrics or Metrics()
    app = create_app(metrics, create_readiness(settings, metrics))
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://workspace")


async def test_live_get_and_head_without_database_under_50_ms() -> None:
    async with _client(_settings(None)) as client:
        for method in ("GET", "HEAD"):
            started = time.perf_counter()
            response = await client.request(method, "/health/live")
            elapsed = time.perf_counter() - started
            assert response.status_code == 200
            assert elapsed < 0.05
        assert (await client.get("/health/live")).json() == {"status": "ok"}


async def test_ready_ok_when_database_available(running_cluster: Cluster) -> None:
    async with _client(_settings(running_cluster.url)) as client:
        for method in ("GET", "HEAD"):
            assert (await client.request(method, "/health/ready")).status_code == 200


async def test_ready_lists_only_failed_check_names_and_recovers(running_cluster: Cluster) -> None:
    async with _client(_settings(running_cluster.url)) as client:
        assert (await client.get("/health/ready")).status_code == 200
        running_cluster.stop()
        assert (await client.get("/health/ready")).status_code == 200  # Wynik pochodzi z pamięci.
        await asyncio.sleep(CACHE_SECONDS + 0.1)
        response = await client.get("/health/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "unavailable", "failed": ["database"]}
        assert "detail" not in response.text
        running_cluster.start()
        await asyncio.sleep(CACHE_SECONDS + 0.1)
        assert (await client.get("/health/ready")).status_code == 200


async def test_ready_fails_without_database_url() -> None:
    async with _client(_settings(None)) as client:
        response = await client.get("/health/ready")
        assert response.status_code == 503
        assert response.json()["failed"] == ["database"]


def test_default_cache_is_30_seconds() -> None:
    assert Settings().ready_cache_seconds == 30.0


@pytest.mark.parametrize(
    "path",
    [
        "/api/workspace/v1/health/live",
        "/api/workspace/v1/health/ready",
        "/api/workspace/v1/metrics",
        "/metrics",
        "/healthz",
    ],
)
async def test_other_paths_do_not_exist_on_http_port(path: str) -> None:
    async with _client(_settings(None)) as client:
        assert (await client.get(path)).status_code == 404


@pytest.mark.parametrize("header", ["X-Forwarded-For", "Forwarded", "Via"])
@pytest.mark.parametrize("path", ["/health/live", "/health/ready"])
async def test_request_through_proxy_is_forbidden(path: str, header: str) -> None:
    async with _client(_settings(None)) as client:
        response = await client.get(path, headers={header: "203.0.113.7"})
        assert response.status_code == 403
        assert response.headers["content-type"] == "application/problem+json"
        assert response.json()["type"].endswith("/forbidden")


async def test_processes_serve_health_on_http_port_and_metrics_on_internal_port(
    running_cluster: Cluster,
) -> None:
    settings = _settings(running_cluster.url, http_port=free_port(), metrics_port=free_port())
    task = asyncio.create_task(serve(settings))
    try:
        async with httpx.AsyncClient() as client:
            http = f"http://127.0.0.1:{settings.http_port}"
            internal = f"http://127.0.0.1:{settings.metrics_port}"
            for _ in range(100):
                try:
                    await client.get(f"{http}/health/live")
                    await client.get(f"{internal}/metrics")
                    break
                except httpx.TransportError:
                    await asyncio.sleep(0.1)
            assert (await client.get(f"{http}/health/ready")).status_code == 200
            metrics = await client.get(f"{internal}/metrics")
            assert metrics.status_code == 200
            assert 'nexus_workspace_dependency_up{dependency="database"} 1.0' in metrics.text
            assert "nexus_workspace_http_requests_total" in metrics.text
            assert (await client.get(f"{http}/metrics")).status_code == 404
            assert (await client.get(f"{internal}/health/live")).status_code == 404
    finally:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
