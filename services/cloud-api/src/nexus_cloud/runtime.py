# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/runtime.py
# Responsibility:   Implements runtime.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zasoby procesu usługi: baza, szyna zdarzeń, weryfikator tokenów, metryki, klient HTTP i konta
Nextcloud."""

from dataclasses import dataclass, field

import httpx
from nexus_api_contracts.tokens import TokenVerifier
from nexus_events.connection import connect
from nexus_events.outbox import Outbox
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from valkey.asyncio import Valkey

from nexus_cloud import auth, database
from nexus_cloud.files.uploads import UploadStore
from nexus_cloud.metrics import ServiceMetrics
from nexus_cloud.nextcloud.accounts import AccountStore, AdminAccount
from nexus_cloud.nextcloud.shares import ShareClient
from nexus_cloud.nextcloud.webdav import DavClient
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
    accounts: AccountStore = field(init=False)
    uploads: UploadStore = field(init=False)
    outbox: Outbox = field(init=False)

    def __post_init__(self) -> None:
        admin = self.settings.nextcloud_admin
        self.accounts = AccountStore(
            self.sessions,
            self.http,
            self.settings.nextcloud_url,
            AdminAccount(admin.user, admin.password),
            self.settings.account_key,
        )
        self.uploads = UploadStore(self.sessions)
        self.outbox = Outbox(self.settings.environment)

    async def files(self, sub: str) -> DavClient:
        """Metoda zwraca klienta WebDAV dysku konta ``sub`` (konto Nextcloud powstaje przy
        pierwszym użyciu)."""
        credentials = await self.accounts.credentials(sub)
        return DavClient(
            self.http, self.settings.nextcloud_url, credentials.user, credentials.password
        )

    async def shares(self, sub: str) -> ShareClient:
        """Metoda zwraca klienta linków publicznych konta ``sub``."""
        credentials = await self.accounts.credentials(sub)
        return ShareClient(
            self.http, self.settings.nextcloud_url, credentials.user, credentials.password
        )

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


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
