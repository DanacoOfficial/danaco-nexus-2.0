# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/tokens.py
# Responsibility:   Implements tokens.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Weryfikacja tokenów dostępu (ES256, JWKS wystawcy) i kontrola zakresów (overview.md, załączniki „Tokeny użytkownika i oświadczenia planu” oraz „Uwierzytelnianie między usługami”)."""

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

import jwt

from nexus_api_contracts.http_transport import get_json
from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.scopes import expand_scopes

ALGORITHMS = ("ES256",)
JWKS_TTL_SECONDS = 300
ACCESS_TOKEN_TYPE = "at+jwt"


@dataclass(frozen=True)
class TokenClaims:
    sub: str
    client_id: str | None
    audience: tuple[str, ...]
    scopes: frozenset[str]
    raw: Mapping[str, Any]

    def has_scope(self, scope: str) -> bool:
        return scope in self.scopes


class JwksCache:
    """Pamięć podręczna JWKS; odświeża po TTL albo gdy brakuje `kid` (rotacja kluczy)."""

    def __init__(
        self,
        url: str,
        *,
        fetch: Callable[[str], Mapping[str, Any]] | None = None,
        ttl: float = JWKS_TTL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._url = url
        self._fetch = fetch or get_json
        self._ttl = ttl
        self._clock = clock
        self._keys: dict[str, Mapping[str, Any]] = {}
        self._loaded_at: float | None = None

    def _refresh(self) -> None:
        document = self._fetch(self._url)
        self._keys = {key["kid"]: key for key in document.get("keys", []) if "kid" in key}
        self._loaded_at = self._clock()

    def key_for(self, kid: str) -> Mapping[str, Any] | None:
        expired = self._loaded_at is None or self._clock() - self._loaded_at > self._ttl
        if expired or kid not in self._keys:
            self._refresh()
        return self._keys.get(kid)


def _token_invalid(detail: str) -> ProblemError:
    return ProblemError("authentication-required", detail, reason="token_invalid")


class TokenVerifier:
    def __init__(self, *, issuer: str, audience: str, jwks: JwksCache, leeway: int = 0):
        self._issuer = issuer
        self._audience = audience
        self._jwks = jwks
        self._leeway = leeway

    def verify(self, token: str) -> TokenClaims:
        try:
            header = jwt.get_unverified_header(token)
            if str(header.get("typ", "")).lower() != ACCESS_TOKEN_TYPE:
                raise _token_invalid("Nieprawidłowy typ tokenu.")
            jwk = self._jwks.key_for(header.get("kid", ""))
            if jwk is None:
                raise _token_invalid("Nieznany klucz podpisu tokenu.")
            claims = jwt.decode(
                token,
                jwt.PyJWK(dict(jwk)).key,
                algorithms=list(ALGORITHMS),
                audience=self._audience,
                issuer=self._issuer,
                leeway=self._leeway,
                options={"require": ["exp", "iat", "sub", "aud", "iss"]},
            )
        except jwt.PyJWTError as error:
            raise _token_invalid("Token jest nieważny albo wygasł.") from error
        return _claims_from(claims)


def _claims_from(claims: Mapping[str, Any]) -> TokenClaims:
    audience = claims["aud"]
    return TokenClaims(
        sub=claims["sub"],
        client_id=claims.get("client_id"),
        audience=(audience,) if isinstance(audience, str) else tuple(audience),
        scopes=expand_scopes(str(claims.get("scope", "")).split()),
        raw=claims,
    )


def require_scope(claims: TokenClaims, scope: str) -> None:
    if not claims.has_scope(scope):
        raise ProblemError(
            "forbidden",
            "Ta operacja wymaga uprawnienia, którego nie ma Twój token.",
            required_scope=scope,
            reason="scope",
        )


def bearer_token(authorization: str | None) -> str:
    if (
        not authorization
        or not authorization.lower().startswith("bearer ")
        or not authorization[7:].strip()
    ):
        raise ProblemError(
            "authentication-required", "Zaloguj się, aby kontynuować.", reason="session_missing"
        )
    return authorization[7:].strip()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
