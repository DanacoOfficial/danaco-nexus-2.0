# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/support.py
# Responsibility:   Implements support.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pomocnicze funkcje testów: tokeny ES256 z JWKS, ustawienia i aplikacje w pamięci procesu."""

from __future__ import annotations

import json
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI
from nexus_api_contracts import tokens
from sqlalchemy.engine import URL

from nexus_billing.catalog.loading import load_pricing
from nexus_billing.config import Settings

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SERVICE_ROOT = Path(__file__).resolve().parents[1]
CATALOG_DIRECTORY = SERVICE_ROOT / "config" / "catalog"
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
        catalog_directory=CATALOG_DIRECTORY,
    )


def http_client(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://billing")


class FakePriceLister:
    """Źródło cen Stripe w pamięci: zwraca ceny zgodne z cennikiem, chyba że test je zmieni."""

    def __init__(self, prices: list[dict[str, Any]] | None = None, error: Exception | None = None):
        self.prices = matching_stripe_prices() if prices is None else prices
        self.error = error
        self.calls: list[list[str]] = []

    async def list_prices(self, lookup_keys: Sequence[str]) -> list[dict[str, Any]]:
        self.calls.append(list(lookup_keys))
        if self.error is not None:
            raise self.error
        return self.prices


def matching_stripe_prices() -> list[dict[str, Any]]:
    """Ceny Stripe dokładnie takie, jakich wymaga `pricing.json` z repozytorium."""
    _, catalog = load_pricing(CATALOG_DIRECTORY)
    return [
        {
            "id": f"price_{plan.code}_{period}",
            "lookup_key": key,
            "active": True,
            "unit_amount": plan.price_minor(period),
            "currency": "pln",
            "tax_behavior": "exclusive",
            "recurring": {"interval": period, "interval_count": 1},
        }
        for plan in catalog.plans
        for period, key in plan.lookup_keys.items()
    ]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
