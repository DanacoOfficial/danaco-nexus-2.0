"""Środowiska uruchomieniowe dla testów: poprawna konfiguracja i baza, która odpowiada albo nie."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import cast
from unittest.mock import AsyncMock

from nexus_chat.config import Settings
from nexus_chat.database import create_engine
from nexus_chat.runtime import Runtime
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

UNREACHABLE_DATABASE_URL = "postgresql+psycopg://chat:test@127.0.0.1:1/nexus_chat"


def settings(database_url: str = UNREACHABLE_DATABASE_URL) -> Settings:
    return Settings(
        environment="test",
        version="1.2.3",
        api_port=9350,
        internal_port=9351,
        database_url=database_url,
    )


def unreachable_runtime() -> Runtime:
    """Baza pod adresem, na którym nic nie nasłuchuje: połączenie jest odrzucane."""
    return Runtime.open(settings())


@asynccontextmanager
async def _answering_session() -> AsyncIterator[AsyncMock]:
    yield AsyncMock()


def answering_runtime() -> Runtime:
    """Baza, której sesja przyjmuje zapytanie kontrolne; silnik jest prawdziwy, ale nieużywany."""
    sessions = cast("async_sessionmaker[AsyncSession]", _answering_session)
    return Runtime(settings=settings(), engine=create_engine(UNREACHABLE_DATABASE_URL), sessions=sessions)
