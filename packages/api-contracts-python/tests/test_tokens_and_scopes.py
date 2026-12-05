# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/tests/test_tokens_and_scopes.py
# Responsibility:   Implements test_tokens_and_scopes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from nexus_api_contracts import scopes, service_auth, tokens
from nexus_api_contracts.problems import ProblemError

ISSUER = "https://identity.example"
AUDIENCE = "nexus-cloud"
ENDPOINT = "https://identity.example/oauth/token"


@pytest.fixture(scope="module")
def key():
    return ec.generate_private_key(ec.SECP256R1())


def jwk_of(key, kid="k1"):
    document = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(key.public_key()))
    return {**document, "kid": kid, "alg": "ES256", "use": "sig"}


def make_token(key, *, kid="k1", typ="at+jwt", **overrides):
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": "user-1",
        "iat": now,
        "exp": now + 300,
        "scope": "nexus.cloud",
        "client_id": "app",
        **overrides,
    }
    return jwt.encode(claims, key, algorithm="ES256", headers={"kid": kid, "typ": typ})


def verifier(key, fetch=None):
    cache = tokens.JwksCache(
        "https://identity.example/jwks", fetch=fetch or (lambda url: {"keys": [jwk_of(key)]})
    )
    return tokens.TokenVerifier(issuer=ISSUER, audience=AUDIENCE, jwks=cache)


def test_valid_token_yields_expanded_scopes(key):
    claims = verifier(key).verify(make_token(key))
    assert claims.sub == "user-1"
    assert claims.has_scope("nexus.cloud.read") and claims.has_scope("nexus.cloud.write")


@pytest.mark.parametrize(
    "overrides",
    [{"aud": "nexus-mail"}, {"iss": "https://obcy.example"}, {"exp": 1, "iat": 0}],
)
def test_wrong_audience_issuer_or_expired_is_rejected(key, overrides):
    with pytest.raises(ProblemError) as error:
        verifier(key).verify(make_token(key, **overrides))
    assert error.value.status == 401


def test_wrong_token_type_is_rejected(key):
    with pytest.raises(ProblemError):
        verifier(key).verify(make_token(key, typ="JWT"))


def test_unknown_key_is_rejected(key):
    with pytest.raises(ProblemError):
        verifier(key).verify(make_token(key, kid="inny"))


def test_token_signed_by_other_key_is_rejected(key):
    with pytest.raises(ProblemError):
        verifier(key).verify(make_token(ec.generate_private_key(ec.SECP256R1())))


def test_garbage_token_is_rejected(key):
    with pytest.raises(ProblemError):
        verifier(key).verify("to-nie-jest-token")


def test_jwks_refreshes_after_ttl_and_on_unknown_kid(key):
    calls = []
    now = [0.0]

    def fetch(url):
        calls.append(url)
        return {"keys": [jwk_of(key)]}

    cache = tokens.JwksCache("https://x.example/jwks", fetch=fetch, ttl=10, clock=lambda: now[0])
    cache.key_for("k1")
    cache.key_for("k1")
    assert len(calls) == 1
    now[0] = 11
    cache.key_for("k1")
    assert len(calls) == 2
    assert cache.key_for("nowy") is None
    assert len(calls) == 3


def test_require_scope_denies_missing_scope(key):
    claims = verifier(key).verify(make_token(key, scope="nexus.cloud.read"))
    tokens.require_scope(claims, "nexus.cloud.read")
    with pytest.raises(ProblemError) as error:
        tokens.require_scope(claims, "nexus.cloud.write")
    assert error.value.extensions["required_scope"] == "nexus.cloud.write"


@pytest.mark.parametrize("header", [None, "", "Basic abc", "Bearer ", "Bearer    "])
def test_bearer_token_requires_valid_header(header):
    with pytest.raises(ProblemError):
        tokens.bearer_token(header)


def test_bearer_token_extracts_value():
    assert tokens.bearer_token("Bearer abc.def") == "abc.def"


def test_scope_expansion_and_transitional_aliases():
    expanded = scopes.expand_scopes(["nexus.mail", "nexus.sync", "openid"])
    assert {"nexus.mail.read", "nexus.mail.write", "nexus.one.sync", "openid"} <= expanded
    assert "nexus.cloud.read" not in expanded
    assert scopes.internal_scope("billing") == "nexus.billing.internal"
    assert scopes.audience_for("billing") == "nexus-billing"


def test_service_token_is_cached_per_audience_until_margin(key):
    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    sent = []
    now = [1000.0]

    def transport(url, form):
        sent.append(dict(form))
        return {"access_token": f"t{len(sent)}", "expires_in": 300}

    client = service_auth.ServiceTokenClient(
        client_id="nexus-mail",
        private_key_pem=pem,
        key_id="svc-1",
        token_url=ENDPOINT,
        transport=transport,
        clock=lambda: now[0],
    )
    assert client.token_for("billing") == "t1"
    assert client.token_for("billing") == "t1"
    assert client.token_for("cloud") == "t2"
    now[0] += 250
    assert client.token_for("billing") == "t3"
    first = sent[0]
    assert first["grant_type"] == "client_credentials"
    assert first["scope"] == "nexus.billing.internal"
    assert first["resource"] == "nexus-billing"
    assertion = jwt.decode(
        first["client_assertion"],
        key.public_key(),
        algorithms=["ES256"],
        audience=ENDPOINT,
        options={"verify_exp": False, "verify_iat": False},
    )
    assert assertion["iss"] == assertion["sub"] == "nexus-mail"
    assert assertion["exp"] - assertion["iat"] == service_auth.ASSERTION_LIFETIME_SECONDS


def test_service_token_rejects_malformed_response(key):
    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    client = service_auth.ServiceTokenClient(
        client_id="c",
        private_key_pem=pem,
        key_id="k",
        token_url=ENDPOINT,
        transport=lambda url, form: {"error": "invalid_client"},
    )
    with pytest.raises(service_auth.ServiceTokenError):
        client.token_for("billing")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
