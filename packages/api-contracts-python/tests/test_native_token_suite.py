# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/tests/test_native_token_suite.py
# Responsibility:   Implements test_native_token_suite.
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
from nexus_api_contracts import native_token_suite as native
from nexus_api_contracts import tokens
from reference_service import create_reference_app

ISSUER = "https://identity.example"
KEY = ec.generate_private_key(ec.SECP256R1())
JWK = {
    **json.loads(jwt.algorithms.ECAlgorithm.to_jwk(KEY.public_key())),
    "kid": "k1",
    "alg": "ES256",
}
PATH = "/api/ref/v1/native/whoami"


def bearer(**claims):
    now = int(time.time())
    payload = {
        "iss": ISSUER,
        "aud": "nexus-ref",
        "sub": "account-1",
        "iat": now,
        "exp": now + 300,
        "scope": "nexus.ref",
        **claims,
    }
    token = jwt.encode(payload, KEY, algorithm="ES256", headers={"kid": "k1", "typ": "at+jwt"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def client():
    verifier = tokens.TokenVerifier(
        issuer=ISSUER,
        audience="nexus-ref",
        jwks=tokens.JwksCache("https://identity.example/jwks", fetch=lambda url: {"keys": [JWK]}),
    )
    return TestClient(create_reference_app(verifier), raise_server_exceptions=False)


def build_target(client, *, accepted_azp="nexus-home-android", rejected_azp="nexus-ref-web"):
    def send(case):
        response = client.request(case.method, case.path, headers=dict(case.headers))
        body = response.json() if response.content else None
        return suite.ContractResponse(
            response.status_code, dict(response.headers), body, response.text
        )

    return native.NativeTokenTarget(
        send=send,
        native_accepted=suite.ContractCase("GET", PATH, bearer(azp=accepted_azp)),
        web_client_rejected=suite.ContractCase("GET", PATH, bearer(azp=rejected_azp)),
    )


def test_reference_service_satisfies_native_token_suite(client):
    native.assert_native_token(build_target(client))


def test_suite_turns_red_when_native_token_is_refused(client):
    issues = native.native_token_violations(build_target(client, accepted_azp="nexus-ref-web"))
    assert any("odrzucony" in issue for issue in issues)


def test_suite_turns_red_when_web_client_token_is_accepted(client):
    issues = native.native_token_violations(build_target(client, rejected_azp="nexus-home-ios"))
    assert any("zamiast 401" in issue for issue in issues)
    with pytest.raises(AssertionError, match="trybu tokenowego"):
        native.assert_native_token(build_target(client, rejected_azp="nexus-home-ios"))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
