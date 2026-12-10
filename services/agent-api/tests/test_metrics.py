# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-api/tests/test_metrics.py
# Responsibility:   Implements test_metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Metryki procesu API agenta: osobny port, żądania według szablonu trasy, odmowy dostępu, baza."""

from __future__ import annotations

import asyncio
import time
import uuid
from pathlib import Path
from typing import Any

import jwt
import pytest
from fastapi.testclient import TestClient
from nexus_agent.account_services import default_account_services
from nexus_agent.config import Settings
from nexus_agent.db import Database
from nexus_agent.events import EventBus
from nexus_agent.storage import FileStorage
from nexus_api_contracts import tokens

from agent_api_process.access import AUDIENCE, OidcAccessPolicy
from agent_api_process.app import Components, create_app, create_internal_app
from agent_api_process.config import HostSettings, SettingsError
from agent_api_process.metrics import ApiMetrics, HttpMetricsMiddleware
from test_host import ISSUER, JWKS_URL, KEY, _jwks


def _token(scope: str) -> dict[str, str]:
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": str(uuid.uuid4()),
        "iat": now,
        "exp": now + 300,
        "scope": scope,
    }
    token = jwt.encode(claims, KEY, algorithm="ES256", headers={"kid": "k1", "typ": "at+jwt"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def clients(tmp_path: Path) -> tuple[TestClient, TestClient]:
    host = HostSettings(
        issuer=ISSUER,
        jwks_url=JWKS_URL,
        api_port=9370,
        version="9.9.9",
        commit="abc",
        environment="test",
    )
    settings = Settings(data_dir=tmp_path / "data")
    verifier = tokens.TokenVerifier(
        issuer=ISSUER, audience=AUDIENCE, jwks=tokens.JwksCache(JWKS_URL, fetch=lambda url: _jwks())
    )
    metrics = ApiMetrics.create(host.version, host.commit, host.environment)
    database = Database(f"sqlite+aiosqlite:///{(tmp_path / 'agent.db').as_posix()}")
    asyncio.run(database.create_schema())
    components = Components(
        host=host,
        settings=settings,
        database=database,
        events=EventBus(""),
        services=default_account_services(settings),
        storage=FileStorage(tmp_path / "files"),
        access=OidcAccessPolicy(verifier),
        metrics=metrics,
    )
    return TestClient(create_app(components)), TestClient(create_internal_app(components, metrics))


def _sample(text: str, name: str, **labels: str) -> float:
    rendered = ",".join(f'{key}="{value}"' for key, value in sorted(labels.items()))
    prefix = f"{name}{{{rendered}}} " if labels else f"{name} "
    line = next(line for line in text.splitlines() if line.startswith(prefix))
    return float(line.rsplit(" ", 1)[1])


def test_metrics_count_requests_by_route_template_and_denials(
    clients: tuple[TestClient, TestClient],
) -> None:
    api, internal = clients
    assert api.get("/api/agent/v1/commands").status_code == 401
    assert api.get("/api/agent/v1/commands", headers=_token("nexus.chat")).status_code == 403
    assert api.get("/api/agent/v1/commands", headers=_token("nexus.agent")).status_code == 200
    run = uuid.uuid4()
    assert api.get(f"/api/agent/v1/runs/{run}", headers=_token("nexus.agent")).status_code == 404
    assert api.get("/api/agent/v1/missing").status_code == 404
    assert api.get("/metrics").status_code == 404, "metryki nie są wystawione na porcie API"

    response = internal.get("/metrics")
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/plain")
    text = response.text
    route = "/commands"
    assert (
        _sample(
            text, "nexus_agent_http_requests_total", method="GET", route=route, status_class="4xx"
        )
        == 2
    )
    assert (
        _sample(
            text, "nexus_agent_http_requests_total", method="GET", route=route, status_class="2xx"
        )
        == 1
    )
    assert (
        _sample(
            text,
            "nexus_agent_http_requests_total",
            method="GET",
            route="/runs/{run_id}",
            status_class="4xx",
        )
        == 1
    )
    assert str(run) not in text, "identyfikatory nie trafiają do etykiet"
    assert (
        _sample(
            text,
            "nexus_agent_http_requests_total",
            method="GET",
            route="unmatched",
            status_class="4xx",
        )
        >= 1
    )
    assert _sample(text, "nexus_agent_auth_failures_total", reason="session_missing") >= 1
    assert _sample(text, "nexus_agent_auth_failures_total", reason="scope") == 1
    assert _sample(text, "nexus_agent_http_requests_in_flight") == 0
    assert (
        _sample(
            text, "nexus_agent_build_info", version="9.9.9", commit="abc", env="test", process="api"
        )
        == 1
    )
    assert _sample(text, "nexus_agent_dependency_up", dependency="postgres") == 1
    assert "nexus_agent_http_request_duration_seconds_bucket" in text


def test_metrics_port_configuration() -> None:
    environment = {"DANACO_NEXUS_2_ISSUER": ISSUER}
    host = HostSettings.from_environment(environment)
    assert (host.api_port, host.metrics_port) == (9370, 9371)
    host = HostSettings.from_environment(
        {
            **environment,
            "DANACO_NEXUS_2_AGENT_METRICS_PORT": "9378",
            "DANACO_NEXUS_2_ENVIRONMENT": "staging",
        }
    )
    assert host.metrics_port == 9378 and host.environment == "staging"
    with pytest.raises(SettingsError, match="METRICS_PORT"):
        HostSettings.from_environment({**environment, "DANACO_NEXUS_2_AGENT_METRICS_PORT": "9370"})
    with pytest.raises(SettingsError, match="METRICS_PORT"):
        HostSettings.from_environment({**environment, "DANACO_NEXUS_2_AGENT_METRICS_PORT": "80"})


def test_event_stream_counts_as_open_stream_until_finished() -> None:
    metrics = ApiMetrics.create("1")
    observed: list[float] = []
    gauge = metrics.streams.labels(kind="sse")

    async def stream_app(scope: object, receive: object, send: Any) -> None:
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [(b"content-type", b"text/event-stream; charset=utf-8")],
            }
        )
        observed.append(gauge._value.get())
        await send({"type": "http.response.body", "body": b"data: x\n\n"})

    client = TestClient(HttpMetricsMiddleware(stream_app, metrics))
    assert client.get("/stream").text == "data: x\n\n"
    assert observed == [1] and gauge._value.get() == 0


def test_pool_gauge_reads_counters() -> None:
    metrics = ApiMetrics.create("1")

    class Pool:
        def checkedout(self) -> int:
            return 3

        def checkedin(self) -> int:
            return 2

    metrics.refresh_pool(Pool())
    metrics.refresh_pool(object())
    assert metrics.db_pool.labels(state="in_use")._value.get() == 3
    assert metrics.db_pool.labels(state="idle")._value.get() == 2


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
