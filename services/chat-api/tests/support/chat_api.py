# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/support/chat_api.py
# Responsibility:   Implements chat_api.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pomocnicze konta testowe, nagłówki tokenów, odczyt `event_outbox` i zakładanie rozmów."""

from typing import Any

import httpx
from sqlalchemy import text

from nexus_chat.runtime import Runtime
from support.tokens import bearer

FIRST_USER = "0193a1b2-0000-7000-8000-00000000000a"
SECOND_USER = "0193a1b2-0000-7000-8000-00000000000b"
THIRD_USER = "0193a1b2-0000-7000-8000-00000000000c"
READ_ONLY = "nexus.chat.read"


def headers_for(sub: str, scope: str = "nexus.chat.read nexus.chat.write") -> dict[str, str]:
    """Funkcja zwraca nagłówek `Authorization` z tokenem konta `sub` i zakresem `scope`."""
    return bearer(sub=sub, scope=scope)


async def outbox(runtime: Runtime) -> list[dict[str, Any]]:
    """Funkcja zwraca koperty zdarzeń z `event_outbox` w kolejności zapisu."""
    async with runtime.sessions() as session:
        rows = await session.execute(text("SELECT envelope FROM app.event_outbox ORDER BY id"))
    return [row[0] for row in rows]


async def direct(api: httpx.AsyncClient, sender: str, other: str) -> dict[str, Any]:
    """Funkcja zakłada albo odczytuje rozmowę bezpośrednią dwóch kont."""
    response = await api.post(
        "/api/chat/v1/conversations",
        headers=headers_for(sender),
        json={"kind": "direct", "member_ids": [other]},
    )
    assert response.status_code in (200, 201), response.text
    body: dict[str, Any] = response.json()
    return body


async def group(
    api: httpx.AsyncClient, owner: str, members: list[str], title: str = "Zespół"
) -> dict[str, Any]:
    """Funkcja zakłada grupę konta `owner` z członkami `members`."""
    response = await api.post(
        "/api/chat/v1/conversations",
        headers=headers_for(owner),
        json={"kind": "group", "title": title, "member_ids": members},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
