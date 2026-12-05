# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/unit/test_ports_and_auth.py
# Responsibility:   Implements test_ports_and_auth.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Podział tras między porty i uwierzytelnianie tras usług."""

from pathlib import Path
from types import ModuleType

import httpx
import pytest
from sqlalchemy.engine import URL

from nexus_billing import app_internal, app_public, app_webhooks
from support import bearer, settings, verifier


def client(module: ModuleType) -> httpx.AsyncClient:
    config = settings(URL.create("postgresql+asyncpg", database="x"), None, Path("migrations"))
    app = module.create_app(config, verifier=verifier())
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://billing")


@pytest.mark.parametrize("module", [app_public, app_webhooks])
@pytest.mark.parametrize("path", ["/metrics", "/api/billing/v1/internal/queues"])
async def test_service_route_on_public_port_returns_404_problem(
    module: ModuleType, path: str
) -> None:
    async with client(module) as http:
        response = await http.get(path, headers=bearer(scope="nexus.billing.internal"))
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["type"].endswith("not-found")


async def test_internal_route_requires_token() -> None:
    async with client(app_internal) as http:
        response = await http.get("/metrics")
    assert response.status_code == 401
    assert response.json()["reason"] == "session_missing"


async def test_internal_route_rejects_user_token_without_internal_scope() -> None:
    async with client(app_internal) as http:
        response = await http.get("/metrics", headers=bearer())
    assert response.status_code == 403
    assert response.json()["required_scope"] == "nexus.billing.internal"


async def test_internal_route_rejects_client_not_on_list() -> None:
    async with client(app_internal) as http:
        response = await http.get(
            "/metrics",
            headers=bearer(scope="nexus.billing.internal", client_id="nexus-chat-service"),
        )
    assert response.status_code == 403
    assert response.json()["reason"] == "client_not_allowed"


async def test_token_for_other_audience_is_rejected() -> None:
    async with client(app_internal) as http:
        response = await http.get("/metrics", headers=bearer(aud="nexus-chat"))
    assert response.status_code == 401


async def test_every_response_carries_request_id() -> None:
    async with client(app_public) as http:
        response = await http.get("/health/live", headers={"X-Request-Id": "not-a-uuid"})
    assert len(response.headers["X-Request-Id"]) == 36

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
