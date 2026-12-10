# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/auth.py
# Responsibility:   Implements auth.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uwierzytelnianie tokenami `nexus-identity`: odbiorca `nexus-chat`, zakresy i klienci
usługowi."""

from collections.abc import Callable, Sequence
from typing import Annotated

from fastapi import Depends, Request
from nexus_api_contracts import internal_routes, scopes, tokens

from nexus_chat.config import Settings

SERVICE_ID = "chat"
AUDIENCE = scopes.audience_for(SERVICE_ID)
INTERNAL_SCOPE = scopes.internal_scope(SERVICE_ID)
READ_SCOPE = f"nexus.{SERVICE_ID}.read"
WRITE_SCOPE = f"nexus.{SERVICE_ID}.write"


def build_verifier(settings: Settings) -> tokens.TokenVerifier:
    return tokens.TokenVerifier(
        issuer=settings.issuer, audience=AUDIENCE, jwks=tokens.JwksCache(settings.jwks_url)
    )


def _claims(request: Request) -> tokens.TokenClaims:
    verifier: tokens.TokenVerifier = request.app.state.runtime.verifier
    return verifier.verify(tokens.bearer_token(request.headers.get("authorization")))


Caller = Annotated[tokens.TokenClaims, Depends(_claims)]


def require_scope(scope: str) -> Callable[[tokens.TokenClaims], tokens.TokenClaims]:
    """Funkcja tworzy zależność trasy użytkownika: token musi być ważny i mieć zakres `scope`
    (inaczej 401 albo 403)."""

    def dependency(caller: Caller) -> tokens.TokenClaims:
        tokens.require_scope(caller, scope)
        return caller

    return dependency


Reader = Annotated[tokens.TokenClaims, Depends(require_scope(READ_SCOPE))]
Writer = Annotated[tokens.TokenClaims, Depends(require_scope(WRITE_SCOPE))]


def internal_client(
    clients: Sequence[str],
) -> tuple[Callable[[tokens.TokenClaims], tokens.TokenClaims], dict[str, list[str]]]:
    """Funkcja tworzy zależność trasy wewnętrznej i opis `x-nexus-clients` do `openapi_extra` tej
    samej trasy."""
    allowed = list(clients)

    def dependency(caller: Caller) -> tokens.TokenClaims:
        tokens.require_scope(caller, INTERNAL_SCOPE)
        internal_routes.check_client_allowed(allowed, caller.client_id)
        return caller

    return dependency, {internal_routes.CLIENTS_EXTENSION: allowed}


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
