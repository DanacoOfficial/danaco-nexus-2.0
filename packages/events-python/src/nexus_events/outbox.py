# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/outbox.py
# Responsibility:   Implements outbox.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapis zdarzenia w transakcji składnika (`event_outbox`) i budzenie przekaźnika."""

from collections.abc import Mapping
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_events.registry import EventRegistry, default_registry
from nexus_events.streams import stream_name
from nexus_events.tables import OUTBOX_CHANNEL, event_outbox


class Outbox:
    def __init__(self, environment: str, registry: EventRegistry | None = None):
        self._environment = environment
        self._registry = registry or default_registry()

    def stream_for(self, event_type: str) -> str:
        return stream_name(self._environment, self._registry.event_type(event_type).owner)

    async def add(self, session: AsyncSession, envelope: Mapping[str, Any]) -> None:
        """Dopisuje wiersz w transakcji sesji; `pg_notify` budzi przekaźnik po `COMMIT`.

        Ponowne dodanie koperty o tym samym `id` jest pomijane, więc powtórzenie
        operacji składnika nie podwaja zdarzenia.
        """
        await session.execute(
            insert(event_outbox)
            .values(id=envelope["id"], stream=self.stream_for(envelope["type"]), envelope=envelope)
            .on_conflict_do_nothing(index_elements=[event_outbox.c.id])
        )
        await session.execute(
            sa.text("SELECT pg_notify(:channel, '')"), {"channel": OUTBOX_CHANNEL}
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
