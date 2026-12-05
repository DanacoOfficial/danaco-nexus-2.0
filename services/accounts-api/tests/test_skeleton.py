# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/test_skeleton.py
# Responsibility:   Implements test_skeleton.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Szkielet HTTP: kontrole stanu bez tokenu, ochrona przed nagłówkami proxy, metryki, błędy."""

import dataclasses

import httpx
import pytest
from fastapi import FastAPI
from settings import make_settings

from nexus_identity.app import Listener, create_public_app
from nexus_identity.health import HealthRegistry
from nexus_identity.metrics import Metrics

PROXY_HEADERS = [
    {"X-Forwarded-For": "1.2.3.4"},
    {"Forwarded": "for=1.2.3.4"},
    {"Via": "1.1 proxy"},
]


def client(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://identity")


async def test_live_answers_without_token(public_app: FastAPI) -> None:
    async with client(public_app) as http:
        response = await http.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_readiness_without_authorization_header(public_app: FastAPI) -> None:
    async with client(public_app) as http:
        response = await http.get("/health/ready", params={"kind": "light"})
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "ok"
    assert body["component"] == "identity"
    assert body["environment"] == "test"
    assert [entry["name"] for entry in body["checks"]] == ["database", "valkey"]
    assert all(entry["ok"] for entry in body["checks"])


async def test_readiness_defaults_to_light_checks(public_app: FastAPI) -> None:
    async with client(public_app) as http:
        response = await http.get("/health/ready", params={"rodzaj": "lekka"})
    assert response.status_code == 200
    assert len(response.json()["checks"]) == 2


async def test_heavy_readiness_includes_migrations(public_app: FastAPI) -> None:
    async with client(public_app) as http:
        response = await http.get("/health/ready", params={"kind": "heavy"})
    assert [entry["name"] for entry in response.json()["checks"]][-1] == "migrations"


async def test_failed_heavy_check_gives_503_but_light_stays_ready(
    broken_registry: HealthRegistry, metrics: Metrics
) -> None:
    app = create_public_app(make_settings(), broken_registry, metrics)
    async with client(app) as http:
        light = await http.get("/health/ready", params={"kind": "light"})
        heavy = await http.get("/health/ready", params={"kind": "heavy"})
    assert light.status_code == 200
    assert heavy.status_code == 503
    assert heavy.json()["status"] == "unavailable"
    assert heavy.json()["checks"][-1] == {
        "name": "migrations",
        "ok": False,
        "warning": False,
        "details": "unavailable",
    }


async def test_unknown_readiness_kind_is_validation_problem(public_app: FastAPI) -> None:
    async with client(public_app) as http:
        response = await http.get("/health/ready", params={"kind": "other"})
    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["type"].endswith("/problems/validation-failed")


@pytest.mark.parametrize("headers", PROXY_HEADERS)
@pytest.mark.parametrize("path", ["/health/live", "/health/ready"])
async def test_health_with_proxy_header_is_forbidden(
    public_app: FastAPI, path: str, headers: dict[str, str]
) -> None:
    async with client(public_app) as http:
        response = await http.get(path, headers=headers)
    assert response.status_code == 403
    assert response.json()["type"].endswith("/problems/forbidden")


async def test_proxy_header_does_not_block_other_routes(internal_app: FastAPI) -> None:
    async with client(internal_app) as http:
        response = await http.get("/metrics", headers={"X-Forwarded-For": "1.2.3.4"})
    assert response.status_code == 200


async def test_metrics_only_on_internal_app(public_app: FastAPI, internal_app: FastAPI) -> None:
    async with client(public_app) as http:
        public = await http.get("/metrics")
    async with client(internal_app) as http:
        await http.get("/health/live")
        internal = await http.get("/metrics")
    assert public.status_code == 404
    assert internal.status_code == 200
    assert 'nexus_identity_build_info{environment="test",role="api",version="0.1.0"} 1.0' in (
        internal.text
    )
    assert 'route="/health/live"' in internal.text


async def test_unknown_route_is_problem_with_request_id(public_app: FastAPI) -> None:
    async with client(public_app) as http:
        response = await http.get("/nothing", headers={"X-Request-Id": "abc"})
    body = response.json()
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert body["type"] == "https://danaco-nexus.pl/problems/not-found"
    assert body["instance"] == "/nothing"
    assert body["request_id"] == "abc"


async def test_wrong_method_is_problem(public_app: FastAPI) -> None:
    async with client(public_app) as http:
        response = await http.post("/health/live")
    assert response.status_code == 405
    assert response.json()["type"].endswith("/problems/bad-request")


async def test_unhandled_error_is_internal_error_problem(public_app: FastAPI) -> None:
    @public_app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("awaria")

    transport = httpx.ASGITransport(app=public_app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://identity") as http:
        response = await http.get("/boom")
    assert response.status_code == 500
    assert response.json()["type"].endswith("/problems/internal-error")
    assert "awaria" not in response.text


def test_listener_is_immutable(public_app: FastAPI) -> None:
    listener = Listener(public_app, 9210)
    with pytest.raises(dataclasses.FrozenInstanceError):
        listener.port = 1  # type: ignore[misc]


def test_health_and_metrics_routes_are_outside_schema(
    public_app: FastAPI, internal_app: FastAPI
) -> None:
    assert public_app.openapi()["paths"] == {}
    assert internal_app.openapi()["paths"] == {}


async def test_request_is_counted_and_timed_by_route_template(
    internal_app: FastAPI, metrics: Metrics
) -> None:
    async with client(internal_app) as http:
        await http.get("/health/live")
    labels = {"method": "GET", "route": "/health/live"}
    counted = metrics.registry.get_sample_value(
        "nexus_identity_http_requests_total", {**labels, "status_class": "2xx"}
    )
    elapsed = metrics.registry.get_sample_value(
        "nexus_identity_http_request_duration_seconds_sum", labels
    )
    assert counted == 1
    assert elapsed is not None and 0 <= elapsed < 5
    assert metrics.registry.get_sample_value("nexus_identity_http_requests_in_flight") == 0


async def test_in_flight_gauge_is_raised_during_request(
    internal_app: FastAPI, metrics: Metrics
) -> None:
    seen: list[float | None] = []

    @internal_app.get("/probe")
    async def probe() -> None:
        seen.append(metrics.registry.get_sample_value("nexus_identity_http_requests_in_flight"))

    async with client(internal_app) as http:
        await http.get("/probe")
    assert seen == [1]


async def test_failed_request_is_counted_as_server_error(
    internal_app: FastAPI, metrics: Metrics
) -> None:
    @internal_app.get("/fail")
    async def fail() -> None:
        raise RuntimeError("awaria")

    transport = httpx.ASGITransport(app=internal_app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://identity") as http:
        await http.get("/fail")
    counted = metrics.registry.get_sample_value(
        "nexus_identity_http_requests_total",
        {"method": "GET", "route": "/fail", "status_class": "5xx"},
    )
    assert counted == 1


def test_duration_buckets_cover_ten_seconds(metrics: Metrics) -> None:
    metrics.duration.labels("GET", "/x").observe(0.001)
    name = "nexus_identity_http_request_duration_seconds_bucket"
    bounds = ["0.005", "0.01", "0.025", "0.05", "0.1", "0.25", "0.5", "1.0", "2.5", "5.0", "10.0"]
    for bound in bounds:
        assert (
            metrics.registry.get_sample_value(name, {"method": "GET", "route": "/x", "le": bound})
            == 1
        )
    assert dataclasses.is_dataclass(metrics)
    with pytest.raises(dataclasses.FrozenInstanceError):
        metrics.registry = None  # type: ignore[misc,assignment]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
