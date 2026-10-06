"""Pomocnicze funkcje testów: tokeny ES256 z JWKS, ustawienia i aplikacje w pamięci procesu."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI
from nexus_api_contracts import tokens
from sqlalchemy.engine import URL

from nexus_billing.config import Settings

ISSUER = "https://identity.example"
JWKS_URL = "https://identity.example/jwks"
KEY = ec.generate_private_key(ec.SECP256R1())


def jwks() -> dict[str, Any]:
    document = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(KEY.public_key()))
    return {"keys": [{**document, "kid": "k1", "alg": "ES256", "use": "sig"}]}


def make_token(**overrides: object) -> str:
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "aud": "nexus-billing",
        "sub": "account-1",
        "iat": now,
        "exp": now + 300,
        "scope": "nexus.billing",
        "client_id": "nexus-home-app",
        **overrides,
    }
    return jwt.encode(claims, KEY, algorithm="ES256", headers={"kid": "k1", "typ": "at+jwt"})


def bearer(**overrides: object) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token(**overrides)}"}


def verifier() -> tokens.TokenVerifier:
    cache = tokens.JwksCache(JWKS_URL, fetch=lambda url: jwks())
    return tokens.TokenVerifier(issuer=ISSUER, audience="nexus-billing", jwks=cache)


def settings(
    url: URL, secrets: Path | None, migrations: Path, required: tuple[str, ...] = ()
) -> Settings:
    return Settings(
        environment="test",
        version="1.2.3",
        database_url=url,
        issuer=ISSUER,
        jwks_url=JWKS_URL,
        secrets_directory=secrets,
        required_secrets=required,
        migrations_directory=migrations,
    )


def http_client(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://billing")
