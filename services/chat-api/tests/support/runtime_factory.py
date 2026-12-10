# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/support/runtime_factory.py
# Responsibility:   Implements runtime_factory.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Środowiska uruchomieniowe dla testów: poprawna konfiguracja i baza, która odpowiada albo nie."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import cast
from unittest.mock import AsyncMock

from nexus_api_contracts.tokens import JwksCache, TokenVerifier
from nexus_events.config import EventBusSettings
from nexus_events.connection import connect
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from nexus_chat.config import Settings
from nexus_chat.database import create_engine
from nexus_chat.metrics import ServiceMetrics
from nexus_chat.runtime import Runtime

ISSUER = "https://identity.test.invalid"
UNREACHABLE_DATABASE_URL = "postgresql+psycopg://chat:test@127.0.0.1:1/nexus_chat"


def settings(api_port: int = 9350, internal_port: int = 9351) -> Settings:
    return Settings(
        environment="test",
        version="1.2.3",
        api_port=api_port,
        internal_port=internal_port,
        database_url=UNREACHABLE_DATABASE_URL,
        issuer=ISSUER,
        jwks_url=f"{ISSUER}/.well-known/jwks.json",
        event_bus=EventBusSettings(environment="test", valkey_socket="/nonexistent/valkey.sock"),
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
    current = settings()
    return Runtime(
        settings=current,
        engine=create_engine(UNREACHABLE_DATABASE_URL),
        sessions=sessions,
        metrics=ServiceMetrics("test"),
        valkey=connect(current.event_bus),
        verifier=TokenVerifier(
            issuer=ISSUER, audience="nexus-chat", jwks=JwksCache(current.jwks_url)
        ),
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
