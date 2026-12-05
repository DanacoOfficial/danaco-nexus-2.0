# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/auth/tokens.py
# Responsibility:   Implements tokens.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Weryfikacja tokenu dostępu i zakresów; wspólna dla tras klienta i tras usług."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from nexus_api_contracts import internal_routes, tokens
from nexus_api_contracts.scopes import internal_scope

from nexus_billing.config import AUDIENCE, COMPONENT, Settings

CLIENT_SCOPE = f"nexus.{COMPONENT}"
INTERNAL_SCOPE = internal_scope(COMPONENT)


def build_verifier(settings: Settings) -> tokens.TokenVerifier:
    return tokens.TokenVerifier(
        issuer=settings.issuer,
        audience=AUDIENCE,
        jwks=tokens.JwksCache(settings.jwks_url),
    )


def current_claims(request: Request) -> tokens.TokenClaims:
    verifier: tokens.TokenVerifier = request.app.state.verifier
    return verifier.verify(tokens.bearer_token(request.headers.get("authorization")))


UserClaims = Annotated[tokens.TokenClaims, Depends(current_claims)]


def user_with_scope(scope: str = CLIENT_SCOPE) -> Callable[[UserClaims], tokens.TokenClaims]:
    def dependency(claims: UserClaims) -> tokens.TokenClaims:
        tokens.require_scope(claims, scope)
        return claims

    return dependency


def service_caller(*allowed_clients: str) -> Callable[[UserClaims], tokens.TokenClaims]:
    """Funkcja wymaga tokenu usługi z zakresem wewnętrznym i klientem z listy `x-nexus-clients`
    trasy."""

    def dependency(claims: UserClaims) -> tokens.TokenClaims:
        tokens.require_scope(claims, INTERNAL_SCOPE)
        internal_routes.check_client_allowed(allowed_clients, claims.client_id)
        return claims

    return dependency

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
