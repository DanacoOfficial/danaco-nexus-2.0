"""Zasoby procesu usługi: baza danych."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from nexus_chat import database
from nexus_chat.config import Settings


@dataclass
class Runtime:
    settings: Settings
    engine: AsyncEngine
    sessions: async_sessionmaker[AsyncSession]

    @classmethod
    def open(cls, settings: Settings) -> "Runtime":
        engine = database.create_engine(settings.database_url)
        return cls(settings=settings, engine=engine, sessions=database.create_sessions(engine))

    async def close(self) -> None:
        await self.engine.dispose()
