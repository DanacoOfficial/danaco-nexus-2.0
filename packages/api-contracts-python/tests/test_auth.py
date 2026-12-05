# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/tests/test_auth.py
# Responsibility:   Implements test_auth.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import time
from dataclasses import dataclass, field

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from nexus_api_contracts import tokens
from nexus_api_contracts.auth import (
    AuthConfig,
    Principal,
    authenticate,
    session_cookie_name,
)
from nexus_api_contracts.problems import ProblemError

ISSUER = "https://identity.example"
APP_ID = "mail"
ORIGIN = "https://mail.danaco-nexus.pl"
SESSION = Principal(
    sub="user-1", scopes=frozenset({"nexus.mail.read"}), client_id=None, mode="cookie"
)


@dataclass
class FakeRequest:
    method: str = "GET"
    headers: dict[str, str] = field(default_factory=dict)
    cookies: dict[str, str] = field(default_factory=dict)


@pytest.fixture(scope="module")
def key():
    return ec.generate_private_key(ec.SECP256R1())


def make_token(key, **overrides):
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "aud": f"nexus-{APP_ID}",
        "sub": "user-1",
        "iat": now,
        "exp": now + 300,
        "scope": "nexus.mail.read",
        "client_id": "nexus-home-android",
        **overrides,
    }
    claims = {name: value for name, value in claims.items() if value is not None}
    return jwt.encode(claims, key, algorithm="ES256", headers={"kid": "k1", "typ": "at+jwt"})


@pytest.fixture
def config(key):
    document = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(key.public_key()))
    jwks = tokens.JwksCache(
        "https://identity.example/jwks",
        fetch=lambda url: {"keys": [{**document, "kid": "k1", "alg": "ES256", "use": "sig"}]},
    )
    return AuthConfig(
        app_id=APP_ID,
        verifier=tokens.TokenVerifier(issuer=ISSUER, audience=f"nexus-{APP_ID}", jwks=jwks),
        resolve_session=lambda value: SESSION if value == "valid-session" else None,
        allowed_origins=frozenset({ORIGIN}),
    )


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def cookie_request(method="GET", **headers):
    return FakeRequest(
        method=method,
        headers=headers,
        cookies={session_cookie_name(APP_ID): "valid-session"},
    )


@pytest.mark.parametrize("client", ["nexus-home-android", "nexus-home-ios", "nexus-home-desktop"])
def test_native_token_is_accepted(key, config, client):
    request = FakeRequest(headers=bearer(make_token(key, client_id=client)))
    principal = authenticate(request, config)
    assert (principal.sub, principal.client_id, principal.mode) == ("user-1", client, "token")
    assert principal.scopes == frozenset({"nexus.mail.read"})


def test_authorized_party_claim_decides_the_client(key, config):
    token = make_token(key, client_id=None, azp="nexus-home-android")
    principal = authenticate(FakeRequest(headers=bearer(token)), config)
    assert principal.client_id == "nexus-home-android"


@pytest.mark.parametrize(
    "overrides",
    [
        {"client_id": "nexus-mail-web"},
        {"client_id": None},
        {"client_id": None, "azp": "nexus-mail-web"},
        {"client_id": "nexus-home-android", "azp": "nexus-mail-web"},
        {"aud": "nexus-cloud"},
    ],
)
def test_other_client_as_bearer_is_rejected_with_401(key, config, overrides):
    request = FakeRequest(headers=bearer(make_token(key, **overrides)))
    with pytest.raises(ProblemError) as error:
        authenticate(request, config)
    assert (error.value.status, error.value.code) == (401, "authentication-required")
    assert error.value.extensions["reason"] == "token_invalid"


def test_bearer_header_never_falls_back_to_cookie(key, config):
    request = cookie_request(Authorization="Bearer nie-token")
    with pytest.raises(ProblemError) as error:
        authenticate(request, config)
    assert error.value.status == 401


def test_authorization_header_name_is_case_insensitive(key, config):
    request = FakeRequest(headers={"authorization": f"Bearer {make_token(key)}"})
    assert authenticate(request, config).mode == "token"


def test_cookie_session_on_safe_method_needs_no_csrf_header(config):
    assert authenticate(cookie_request("GET"), config) == SESSION


def test_cookie_session_on_write_needs_csrf_header_and_origin(config):
    headers = {"X-Nexus-Request": "1", "Origin": ORIGIN}
    assert authenticate(cookie_request("POST", **headers), config) == SESSION


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Origin": ORIGIN},
        {"X-Nexus-Request": "1"},
        {"X-Nexus-Request": "1", "Origin": "https://obcy.example"},
        {"X-Nexus-Request": "0", "Origin": ORIGIN},
    ],
)
def test_cookie_session_on_write_without_csrf_proof_is_forbidden(config, headers):
    with pytest.raises(ProblemError) as error:
        authenticate(cookie_request("DELETE", **headers), config)
    assert (error.value.status, error.value.extensions["reason"]) == (403, "csrf")


def test_bearer_write_skips_csrf_checks(key, config):
    request = FakeRequest(method="POST", headers=bearer(make_token(key)))
    assert authenticate(request, config).mode == "token"


@pytest.mark.parametrize("cookies", [{}, {session_cookie_name(APP_ID): "nieznana"}])
def test_missing_or_unknown_session_is_401(config, cookies):
    with pytest.raises(ProblemError) as error:
        authenticate(FakeRequest(cookies=cookies), config)
    assert (error.value.status, error.value.extensions["reason"]) == (401, "session_missing")


def test_cookie_name_uses_host_prefix():
    assert session_cookie_name("mail") == "__Host-nexus_mail_session"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
