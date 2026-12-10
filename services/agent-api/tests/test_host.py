# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-api/tests/test_host.py
# Responsibility:   Implements test_host.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Host HTTP agenta: tokeny OIDC, błędy RFC 9457, zdrowie i trasy pod `/api/agent/v1`."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from nexus_agent.account_services import default_account_services
from nexus_agent.config import Settings
from nexus_agent.db import Database
from nexus_agent.events import EventBus
from nexus_agent.storage import FileStorage
from nexus_api_contracts import tokens

from agent_api_process.access import AUDIENCE, OidcAccessPolicy
from agent_api_process.app import Components, create_app
from agent_api_process.config import HostSettings, SettingsError

ISSUER = "https://identity.example"
JWKS_URL = "https://identity.example/jwks"
KEY = ec.generate_private_key(ec.SECP256R1())
OWNER = str(uuid.uuid4())
COMMANDS = "/api/agent/v1/commands"


def _jwks() -> dict[str, Any]:
    document = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(KEY.public_key()))
    return {"keys": [{**document, "kid": "k1", "alg": "ES256", "use": "sig"}]}


def _bearer(**overrides: object) -> dict[str, str]:
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": OWNER,
        "iat": now,
        "exp": now + 300,
        "scope": "nexus.agent",
        "client_id": "nexus-agent-web",
        **overrides,
    }
    token = jwt.encode(claims, KEY, algorithm="ES256", headers={"kid": "k1", "typ": "at+jwt"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    host = HostSettings(issuer=ISSUER, jwks_url=JWKS_URL, api_port=9370, version="9.9.9")
    settings = Settings(data_dir=tmp_path / "data")
    verifier = tokens.TokenVerifier(
        issuer=ISSUER,
        audience=AUDIENCE,
        jwks=tokens.JwksCache(JWKS_URL, fetch=lambda url: _jwks()),
    )
    components = Components(
        host=host,
        settings=settings,
        database=Database(f"sqlite+aiosqlite:///{(tmp_path / 'agent.db').as_posix()}"),
        events=EventBus(""),
        services=default_account_services(settings),
        storage=FileStorage(tmp_path / "files"),
        access=OidcAccessPolicy(verifier),
    )
    return TestClient(create_app(components))


def test_request_without_token_is_problem_401(client: TestClient) -> None:
    response = client.get(COMMANDS)
    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["type"].endswith("authentication-required")


def test_token_without_agent_scope_is_forbidden(client: TestClient) -> None:
    response = client.get(COMMANDS, headers=_bearer(scope="nexus.chat"))
    assert response.status_code == 403
    assert response.json()["reason"] == "scope"


def test_token_for_other_audience_is_rejected(client: TestClient) -> None:
    assert client.get(COMMANDS, headers=_bearer(aud="nexus-chat")).status_code == 401


def test_subject_must_be_account_identifier(client: TestClient) -> None:
    response = client.get(COMMANDS, headers=_bearer(sub="not-a-uuid"))
    assert response.status_code == 401
    assert response.json()["reason"] == "token_invalid"


def test_valid_token_reaches_routes_under_api_prefix(client: TestClient) -> None:
    response = client.get(COMMANDS, headers=_bearer())
    assert response.status_code == 200
    assert "polecenia" in response.json()
    assert client.get("/api/polecenia", headers=_bearer()).status_code == 404


def test_unknown_path_is_problem_404_with_request_id(client: TestClient) -> None:
    identifier = str(uuid.uuid4())
    response = client.get("/api/agent/v1/missing", headers={"X-Request-Id": identifier})
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers["x-request-id"] == identifier


def test_health_live_and_ready(client: TestClient) -> None:
    assert client.get("/health/live").status_code == 200
    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json() == {
        "status": "ok",
        "version": "9.9.9",
        "checks": {"database": "ok"},
    }


def test_settings_require_issuer() -> None:
    with pytest.raises(SettingsError):
        HostSettings.from_environment({})
    settings = HostSettings.from_environment({"DANACO_NEXUS_2_ISSUER": ISSUER})
    assert settings.api_port == 9370
    assert settings.jwks_url == f"{ISSUER}/.well-known/jwks.json"


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
