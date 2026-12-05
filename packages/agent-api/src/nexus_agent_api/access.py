# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/access.py
# Responsibility:   Implements access.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Dostęp do tras API: uwierzytelnienie wywołującego i jego właściciel zasobów.

Decyzję o dostępie podejmuje dostawca ``AccessPolicy`` zapisany w ``app.state.access``;
trasy znają wyłącznie ten interfejs, nie sposób weryfikacji tokenów.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Protocol

from fastapi import Depends, Request

#: Zakresy tokenu uprawniające do tras agenta; ``nexus.assistant`` to nazwa z okresu zgodności.
API_SCOPES = ("nexus.agent", "nexus.assistant")


@dataclass(frozen=True, slots=True)
class Principal:
    """Uwierzytelniony wywołujący: konto, na którego zasobach pracuje."""

    owner_id: uuid.UUID
    #: Pole zawiera nazwę aplikacji klienckiej, gdy wywołanie idzie tokenem delegowanym; dla sesji
    #: jest puste.
    client: str = ""

    @property
    def delegated(self) -> bool:
        return bool(self.client)


class AccessPolicy(Protocol):
    """Dostawca uwierzytelnienia; odmowa to ``HTTPException`` (401, 402, 403)."""

    async def authenticate(self, request: Request, scopes: tuple[str, ...]) -> Principal: ...


async def require_access(request: Request) -> Principal:
    """Zależność tras: uwierzytelnia żądanie i zapamiętuje wywołującego w ``request.state``."""
    principal = getattr(request.state, "principal", None)
    if principal is None:
        policy: AccessPolicy = request.app.state.access
        principal = await policy.authenticate(request, API_SCOPES)
        request.state.principal = principal
    return principal


async def current_owner(principal: Principal = Depends(require_access)) -> uuid.UUID:
    """Konto, do którego należą zasoby wskazane w żądaniu."""
    return principal.owner_id

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
