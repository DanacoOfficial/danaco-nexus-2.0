# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/service/events.py
# Responsibility:   Implements events.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapis zdarzeń `chat.*` do `event_outbox` w transakcji zmiany.

Zdarzenia niosą wyłącznie identyfikatory, numery i flagi; nie zawierają treści wiadomości, tytułów
rozmów ani nazw plików (rozdział „Zdarzenia publikowane i konsumowane” architektury czatu).
"""

from typing import Any

from nexus_events.envelope import build_event
from nexus_events.outbox import Outbox
from sqlalchemy.ext.asyncio import AsyncSession

SOURCE = "nexus-chat/api"


async def publish(
    session: AsyncSession,
    outbox: Outbox,
    event_type: str,
    subject: str,
    data: dict[str, Any],
    request_id: str | None,
) -> None:
    """Funkcja buduje kopertę zdarzenia i dopisuje ją do `event_outbox` w bieżącej transakcji."""
    envelope = build_event(
        event_type, source=SOURCE, subject=subject, data=data, request_id=request_id
    )
    await outbox.add(session, envelope)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
