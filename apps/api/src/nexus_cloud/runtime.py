"""Zasoby procesu usługi: baza, szyna zdarzeń, weryfikator tokenów, metryki i klient HTTP."""

from dataclasses import dataclass

import httpx
from nexus_api_contracts.tokens import TokenVerifier
from nexus_events.connection import connect
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from valkey.asyncio import Valkey

from nexus_cloud import auth, database
from nexus_cloud.metrics import ServiceMetrics
from nexus_cloud.settings import Settings

HTTP_TIMEOUT_SECONDS = 3.0


@dataclass
class Runtime:
    settings: Settings
    engine: AsyncEngine
    sessions: async_sessionmaker[AsyncSession]
    valkey: Valkey
    verifier: TokenVerifier
    metrics: ServiceMetrics
    http: httpx.AsyncClient

    @classmethod
    def open(cls, settings: Settings) -> "Runtime":
        engine = database.create_engine(settings.database_url)
        return cls(
            settings=settings,
            engine=engine,
            sessions=database.create_sessions(engine),
            valkey=connect(settings.event_bus),
            verifier=auth.build_verifier(settings),
            metrics=ServiceMetrics(settings.environment),
            http=httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, follow_redirects=False),
        )

    async def close(self) -> None:
        await self.http.aclose()
        await self.valkey.aclose()
        await self.engine.dispose()
