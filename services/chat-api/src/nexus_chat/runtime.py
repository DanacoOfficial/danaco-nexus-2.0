# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/runtime.py
# Responsibility:   Implements runtime.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zasoby procesu usługi: baza, szyna zdarzeń, weryfikator tokenów, metryki."""

from dataclasses import dataclass, field

from nexus_api_contracts.tokens import TokenVerifier
from nexus_events.connection import connect
from nexus_events.outbox import Outbox
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from valkey.asyncio import Valkey

from nexus_chat import auth, database
from nexus_chat.config import Settings
from nexus_chat.metrics import ServiceMetrics


@dataclass
class Runtime:
    settings: Settings
    engine: AsyncEngine
    sessions: async_sessionmaker[AsyncSession]
    metrics: ServiceMetrics
    valkey: Valkey
    verifier: TokenVerifier
    outbox: Outbox = field(init=False)

    def __post_init__(self) -> None:
        self.outbox = Outbox(self.settings.environment)

    @classmethod
    def open(cls, settings: Settings) -> "Runtime":
        engine = database.create_engine(settings.database_url)
        return cls(
            settings=settings,
            engine=engine,
            sessions=database.create_sessions(engine),
            metrics=ServiceMetrics(settings.environment),
            valkey=connect(settings.event_bus),
            verifier=auth.build_verifier(settings),
        )

    async def close(self) -> None:
        await self.valkey.aclose()
        await self.engine.dispose()


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
