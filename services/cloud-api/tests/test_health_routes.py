# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_health_routes.py
# Responsibility:   Implements test_health_routes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from nexus_api_contracts import request_id

from conftest import serving
from nexus_cloud.app import create_api_app, create_internal_app
from nexus_cloud.runtime import Runtime
from nexus_cloud.settings import Settings
from support import extra_routes

PROXY_HEADERS = ["X-Forwarded-For", "Forwarded", "Via"]


def test_live_answers_without_token(api_client: TestClient) -> None:
    response = api_client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("header", PROXY_HEADERS)
@pytest.mark.parametrize("path", ["/health/live", "/health/ready"])
def test_proxied_request_is_rejected_with_problem(
    api_client: TestClient, header: str, path: str
) -> None:
    response = api_client.get(path, headers={header: "203.0.113.7"})
    assert response.status_code == 403
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["reason"] == "client_not_allowed"


@pytest.mark.parametrize(
    "path",
    ["/metrics", "/healthz", "/readyz", "/health", "/health/other", "/docs", "/openapi.json"],
)
def test_api_port_serves_nothing_outside_health_and_prefix(
    api_client: TestClient, path: str
) -> None:
    response = api_client.get(path)
    assert response.status_code == 404
    assert response.json()["type"].endswith("/not-found")


def test_internal_port_serves_metrics_but_not_health(internal_client: TestClient) -> None:
    assert internal_client.get("/metrics").status_code == 200
    for path in ("/health/live", "/health/ready"):
        assert internal_client.get(path).status_code == 404


def test_metrics_use_prometheus_format_and_service_names(
    api_client: TestClient, internal_client: TestClient
) -> None:
    api_client.get("/health/live")
    api_client.get("/nie-ma-takiej-trasy")
    body = internal_client.get("/metrics").text
    assert "nexus_cloud_http_requests_total" in body
    assert 'status_class="2xx"' in body and 'status_class="4xx"' in body
    assert "nexus_events_outbox_oldest_seconds" in body


def test_every_response_carries_request_id(api_client: TestClient) -> None:
    supplied = "0192f3a4-5b6c-4d8e-9f00-112233445566"
    echoed = api_client.get("/health/live", headers={request_id.HEADER: supplied})
    assert echoed.headers[request_id.HEADER] == supplied
    generated = api_client.get("/health/live", headers={request_id.HEADER: "not-a-uuid"})
    assert request_id.is_valid_request_id(generated.headers[request_id.HEADER])
    assert generated.headers[request_id.HEADER] != "not-a-uuid"


def test_other_http_errors_are_bad_request_problems(runtime: Runtime) -> None:
    app = create_api_app(runtime, [extra_routes.user_routes()])
    with serving(app, runtime) as client:
        response = client.get("/api/cloud/v1/test-bad-request")
        assert response.status_code == 400
        assert response.json()["type"].endswith("/bad-request")
        assert client.post("/health/live").status_code == 404


def test_request_id_is_available_to_handlers(runtime: Runtime) -> None:
    app = create_api_app(runtime, [extra_routes.user_routes()])
    supplied = "0192f3a4-5b6c-4d8e-9f00-112233445566"
    with serving(app, runtime) as client:
        response = client.get(
            "/api/cloud/v1/test-request-id", headers={request_id.HEADER: supplied}
        )
        assert response.json() == {"request_id": supplied}


def test_metrics_scrape_survives_unreachable_event_bus(
    environment: dict[str, str], tmp_path: Path
) -> None:
    unreachable = {**environment, "DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET": str(tmp_path / "missing.sock")}
    runtime = Runtime.open(Settings.from_environment(unreachable))
    with serving(create_internal_app(runtime), runtime) as client:
        response = client.get("/metrics")
    assert response.status_code == 200
    assert "nexus_cloud_http_requests_total" in response.text

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
