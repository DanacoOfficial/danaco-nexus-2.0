# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-api/src/agent_api_process/access.py
# Responsibility:   Implements access.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Dostęp do tras agenta tokenami `nexus-identity` (ES256, odbiorca `nexus-agent`)."""

import uuid

from fastapi import Request
from nexus_agent_api.access import Principal
from nexus_api_contracts import scopes, tokens
from nexus_api_contracts.problems import ProblemError

from agent_api_process.config import HostSettings

SERVICE_ID = "agent"
AUDIENCE = scopes.audience_for(SERVICE_ID)


def build_verifier(settings: HostSettings) -> tokens.TokenVerifier:
    return tokens.TokenVerifier(
        issuer=settings.issuer,
        audience=AUDIENCE,
        jwks=tokens.JwksCache(settings.jwks_url),
    )


def _delegating_client(claims: tokens.TokenClaims) -> str:
    """Token z wymiany RFC 8693 niesie `act`; wtedy klient działający w imieniu konta jest
    zapisywany przy rozmowie. Token sesji pierwszej strony daje pusty napis."""
    actor = claims.raw.get("act")
    if isinstance(actor, dict):
        return str(actor.get("client_id") or actor.get("sub") or claims.client_id or "")
    return ""


class OidcAccessPolicy:
    """Wywołujący to konto `sub` ważnego tokenu z jednym z zakresów tras agenta."""

    def __init__(self, verifier: tokens.TokenVerifier) -> None:
        self._verifier = verifier

    async def authenticate(self, request: Request, required: tuple[str, ...]) -> Principal:
        claims = self._verifier.verify(tokens.bearer_token(request.headers.get("authorization")))
        if not any(claims.has_scope(scope) for scope in required):
            raise ProblemError(
                "forbidden",
                "Token nie ma zakresu Agenta Nexus.",
                reason="scope",
                required_scope=required[0],
            )
        try:
            owner = uuid.UUID(claims.sub)
        except ValueError as error:
            raise ProblemError(
                "authentication-required",
                "Token nie wskazuje konta.",
                reason="token_invalid",
            ) from error
        return Principal(owner, client=_delegating_client(claims))


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
