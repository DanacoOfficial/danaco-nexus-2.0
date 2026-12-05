# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/tests/test_contract_suite.py
# Responsibility:   Implements test_contract_suite.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from nexus_api_contracts import contract_suite as suite
from nexus_api_contracts import tokens
from reference_service import create_reference_app

ISSUER = "https://identity.example"
AUDIENCE = "nexus-ref"
KEY = ec.generate_private_key(ec.SECP256R1())
JWK = {
    **json.loads(jwt.algorithms.ECAlgorithm.to_jwk(KEY.public_key())),
    "kid": "k1",
    "alg": "ES256",
}


def token(scope="nexus.ref", sub="account-1", **claims):
    now = int(time.time())
    payload = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": sub,
        "iat": now,
        "exp": now + 300,
        "scope": scope,
        "client_id": "app",
        **claims,
    }
    return jwt.encode(payload, KEY, algorithm="ES256", headers={"kid": "k1", "typ": "at+jwt"})


def bearer(**kwargs):
    return {"Authorization": f"Bearer {token(**kwargs)}"}


def build_target(*, unlisted_internal_route=False):
    verifier = tokens.TokenVerifier(
        issuer=ISSUER,
        audience=AUDIENCE,
        jwks=tokens.JwksCache("https://identity.example/jwks", fetch=lambda url: {"keys": [JWK]}),
    )
    app = create_reference_app(verifier, unlisted_internal_route=unlisted_internal_route)
    client = TestClient(app, raise_server_exceptions=False)

    def send(case):
        response = client.request(
            case.method, case.path, headers=dict(case.headers), json=case.json
        )
        body = response.json() if response.content else None
        return suite.ContractResponse(
            response.status_code, dict(response.headers), body, response.text
        )

    prefix = "/api/ref/v1"
    return suite.ContractTarget(
        send=send,
        openapi=app.openapi(),
        unauthenticated=suite.ContractCase("GET", f"{prefix}/items/item-1"),
        forbidden=suite.ContractCase("GET", f"{prefix}/admin", bearer()),
        missing=suite.ContractCase("GET", f"{prefix}/nie-ma-takiej-trasy", bearer()),
        invalid=suite.ContractCase("POST", f"{prefix}/items", bearer(), {"name": ""}),
        server_error=suite.ContractCase("GET", f"{prefix}/failure", bearer()),
        other_account_resource=suite.ContractCase(
            "GET", f"{prefix}/items/item-1", bearer(sub="account-2")
        ),
        exception_marker="secret-internal-detail",
        free_account_premium=suite.ContractCase(
            "GET", f"{prefix}/premium/report", bearer(plan="free")
        ),
    )


def test_reference_service_satisfies_shared_contract():
    suite.assert_contract(build_target())


def test_internal_route_without_clients_turns_suite_red():
    with pytest.raises(AssertionError, match="x-nexus-clients"):
        suite.assert_contract(build_target(unlisted_internal_route=True))


def test_reference_service_accepts_listed_internal_client():
    target = build_target()
    case = suite.ContractCase(
        "GET",
        "/api/ref/v1/internal/ping",
        bearer(scope="nexus.ref.internal", client_id="nexus-platform-service"),
    )
    assert target.send(case).status == 200
    other = suite.ContractCase(
        "GET", "/api/ref/v1/internal/ping", bearer(scope="nexus.ref.internal", client_id="obcy")
    )
    assert target.send(other).status == 403


def test_suite_reports_leaked_exception_text_and_wrong_status():
    target = build_target()
    leaking = suite.ContractTarget(
        **{
            **target.__dict__,
            "send": lambda case: suite.ContractResponse(
                500,
                {},
                {"detail": "Traceback secret-internal-detail"},
                "Traceback secret-internal-detail",
            ),
        }
    )
    issues = suite.contract_violations(leaking)
    assert any("zamiast 401" in issue for issue in issues)
    assert any("treść wyjątku" in issue for issue in suite.server_error_violations(leaking))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
