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
"""Zasoby procesu usługi: baza, metryki."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from nexus_chat import database
from nexus_chat.config import Settings
from nexus_chat.metrics import ServiceMetrics


@dataclass
class Runtime:
    settings: Settings
    engine: AsyncEngine
    sessions: async_sessionmaker[AsyncSession]
    metrics: ServiceMetrics

    @classmethod
    def open(cls, settings: Settings) -> "Runtime":
        engine = database.create_engine(settings.database_url)
        return cls(
            settings=settings,
            engine=engine,
            sessions=database.create_sessions(engine),
            metrics=ServiceMetrics(settings.environment),
        )

    async def close(self) -> None:
        await self.engine.dispose()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
