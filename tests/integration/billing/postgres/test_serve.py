# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres/test_serve.py
# Responsibility:   Implements test_serve.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Proces usługi: porty HTTP i wewnętrzny w jednym procesie, nasłuch na 127.0.0.1."""

import asyncio
import socket
from pathlib import Path

import httpx
import pytest
from nexus_billing.config import ConfigError
from nexus_billing.serve import port_from, serve
from postgres_cluster import Cluster
from support import ISSUER, JWKS_URL

pytestmark = pytest.mark.postgres


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


async def wait_for(url: str) -> httpx.Response:
    async with httpx.AsyncClient() as http:
        for _ in range(100):
            try:
                return await http.get(url)
            except httpx.TransportError:
                await asyncio.sleep(0.1)
    raise AssertionError(f"{url} nie odpowiada")


async def test_api_role_serves_client_and_internal_ports(migrated: Cluster, tmp_path: Path) -> None:
    http_port, internal_port = free_port(), free_port()
    (tmp_path / "service-key.pem").write_text("klucz testowy")
    (tmp_path / "stripe-secret-key").write_text("rk_test_" + "a" * 24)
    env = {
        **migrated.environment("nexus_billing_test_app"),
        "DANACO_NEXUS_2_BILLING_ENVIRONMENT": "test",
        "DANACO_NEXUS_2_BILLING_STRIPE_API_VERSION": "2025-09-30.clover",
        "DANACO_NEXUS_2_BILLING_OIDC_ISSUER": ISSUER,
        "DANACO_NEXUS_2_BILLING_JWKS_URL": JWKS_URL,
        "DANACO_NEXUS_2_BILLING_HTTP_PORT": str(http_port),
        "DANACO_NEXUS_2_BILLING_INTERNAL_PORT": str(internal_port),
        "CREDENTIALS_DIRECTORY": str(tmp_path),
    }
    task = asyncio.create_task(serve("api", env))
    try:
        live = await wait_for(f"http://127.0.0.1:{http_port}/health/live")
        metrics = await wait_for(f"http://127.0.0.1:{internal_port}/metrics")
        public_metrics = await wait_for(f"http://127.0.0.1:{http_port}/metrics")
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    assert live.status_code == 200
    assert metrics.status_code == 401
    assert public_metrics.status_code == 404


def test_port_setting_must_be_numeric() -> None:
    with pytest.raises(ConfigError, match="HTTP_PORT"):
        port_from({"DANACO_NEXUS_2_BILLING_HTTP_PORT": "abc"}, "HTTP_PORT")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
