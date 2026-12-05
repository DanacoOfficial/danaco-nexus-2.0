# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/auth.py
# Responsibility:   Implements auth.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uwierzytelnienie żądania w BFF aplikacji: ciasteczko sesji albo token natywny (dokument „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, rozdział „Tryb tokenowy BFF”)."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Literal, Protocol

from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.tokens import TokenClaims, TokenVerifier, bearer_token

NATIVE_CLIENT_IDS = frozenset({"nexus-home-android", "nexus-home-ios", "nexus-home-desktop"})
CSRF_HEADER = "X-Nexus-Request"
CSRF_VALUE = "1"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


class RequestView(Protocol):
    """Minimum potrzebne do uwierzytelnienia; spełniają je żądania Starlette i FastAPI."""

    @property
    def method(self) -> str: ...

    @property
    def headers(self) -> Mapping[str, str]: ...

    @property
    def cookies(self) -> Mapping[str, str]: ...


@dataclass(frozen=True)
class Principal:
    sub: str
    scopes: frozenset[str]
    client_id: str | None
    mode: Literal["cookie", "token"]


SessionResolver = Callable[[str], Principal | None]


@dataclass(frozen=True)
class AuthConfig:
    app_id: str
    verifier: TokenVerifier
    resolve_session: SessionResolver
    allowed_origins: frozenset[str]


def session_cookie_name(app_id: str) -> str:
    return f"__Host-nexus_{app_id}_session"


def _header(headers: Mapping[str, str], name: str) -> str | None:
    wanted = name.lower()
    return next((value for key, value in headers.items() if key.lower() == wanted), None)


def _token_invalid(detail: str) -> ProblemError:
    return ProblemError("authentication-required", detail, reason="token_invalid")


def _token_client(claims: TokenClaims) -> str:
    authorized_party = claims.raw.get("azp")
    if authorized_party is not None and claims.client_id not in (None, authorized_party):
        raise _token_invalid("Token niesie sprzeczne oświadczenia klienta.")
    client = authorized_party if authorized_party is not None else claims.client_id
    if client not in NATIVE_CLIENT_IDS:
        raise _token_invalid("Ten token nie może być użyty jako Bearer w tej aplikacji.")
    return client


def _authenticate_token(request: RequestView, config: AuthConfig) -> Principal:
    claims = config.verifier.verify(bearer_token(_header(request.headers, "Authorization")))
    return Principal(
        sub=claims.sub,
        scopes=claims.scopes,
        client_id=_token_client(claims),
        mode="token",
    )


def _check_csrf(request: RequestView, config: AuthConfig) -> None:
    if request.method.upper() in SAFE_METHODS:
        return
    marked = _header(request.headers, CSRF_HEADER) == CSRF_VALUE
    if not marked or _header(request.headers, "Origin") not in config.allowed_origins:
        raise ProblemError(
            "forbidden", "Żądanie nie przeszło kontroli pochodzenia.", reason="csrf"
        )


def _authenticate_cookie(request: RequestView, config: AuthConfig) -> Principal:
    value = request.cookies.get(session_cookie_name(config.app_id))
    principal = config.resolve_session(value) if value else None
    if principal is None:
        raise ProblemError(
            "authentication-required", "Zaloguj się, aby kontynuować.", reason="session_missing"
        )
    _check_csrf(request, config)
    return principal


def authenticate(request: RequestView, config: AuthConfig) -> Principal:
    """`Authorization` wybiera tryb tokenowy bez powrotu do ciasteczka; CSRF dotyczy tylko ciasteczka."""
    if _header(request.headers, "Authorization") is not None:
        return _authenticate_token(request, config)
    return _authenticate_cookie(request, config)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
