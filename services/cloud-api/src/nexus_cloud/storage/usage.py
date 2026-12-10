# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/storage/usage.py
# Responsibility:   Measures the cloud storage component of an account.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pomiar składowej ``cloud`` konta i rozbicie ``used_by_source``.

Zajętość to ``quota-used-bytes`` konta Nextcloud. Rozbicie podaje ``oc:size`` folderów
domyślnych aplikacji, kosza i wersji; ``files`` to zajętość pomniejszona o foldery aplikacji.
Kosz i wersje leżą według założenia z ``docs/architecture/cloud.md`` (rozdział 4.2) poza
``quota-used-bytes``, więc nie pomniejszają ``files``. Wynik trafia do tabeli
``app.storage_usage_reports`` i do pamięci Valkey ``cloud:quota:<sub>`` na 30 sekund.
"""

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Final

from nexus_api_contracts.problems import ProblemError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_cloud.nextcloud.webdav import DavClient

#: Folder domyślny aplikacji przypada źródłu rozbicia o tej nazwie.
SOURCE_FOLDERS: Final = {
    "photos": "/Zdjęcia",
    "chat": "/Nexus Chat",
    "wallet": "/Wallet",
    "mail_exports": "/Nexus Mail",
    "profile_backups": "/Kopie zapasowe/Nexus One",
}
CACHE_SECONDS: Final = 30

_UPSERT: Final = text(
    "INSERT INTO app.storage_usage_reports "
    "(user_id, nextcloud_uid, measured_bytes, measured_at, breakdown) "
    "VALUES (:sub, :uid, :used, :measured_at, CAST(:breakdown AS jsonb)) "
    "ON CONFLICT (user_id) DO UPDATE SET nextcloud_uid = excluded.nextcloud_uid, "
    "measured_bytes = excluded.measured_bytes, measured_at = excluded.measured_at, "
    "breakdown = excluded.breakdown"
)


@dataclass(frozen=True)
class Usage:
    """Klasa opisuje pomiar przestrzeni konta; ``allowance_bytes`` = ``None`` oznacza brak
    kwoty."""

    allowance_bytes: int | None
    used_bytes: int
    available_bytes: int | None
    used_by_source: dict[str, int]
    measured_at: datetime

    def to_json(self) -> str:
        document = asdict(self)
        document["measured_at"] = self.measured_at.isoformat()
        return json.dumps(document)

    @classmethod
    def from_json(cls, raw: str) -> "Usage":
        document = json.loads(raw)
        document["measured_at"] = datetime.fromisoformat(document["measured_at"])
        return cls(**document)


async def _folder_size(dav: DavClient, path: str) -> int:
    try:
        return (await dav.info(path)).size
    except ProblemError as error:
        if error.code == "not-found":
            return 0
        raise


async def measure(dav: DavClient) -> Usage:
    """Funkcja mierzy przestrzeń konta i rozbija ją na źródła."""
    space = await dav.space()
    sources = {name: await _folder_size(dav, path) for name, path in SOURCE_FOLDERS.items()}
    sources["files"] = max(0, space.used_bytes - sum(sources.values()))
    sources["trash"] = await dav.collection_size("trash")
    sources["versions"] = await dav.collection_size("versions")
    allowance = None
    if space.available_bytes is not None:
        allowance = space.used_bytes + space.available_bytes
    return Usage(
        allowance_bytes=allowance,
        used_bytes=space.used_bytes,
        available_bytes=space.available_bytes,
        used_by_source=sources,
        measured_at=datetime.now(UTC),
    )


async def save(session: AsyncSession, sub: str, uid: str, usage: Usage) -> None:
    """Funkcja zapisuje ostatni pomiar konta w ``app.storage_usage_reports``."""
    await session.execute(
        _UPSERT,
        {
            "sub": sub,
            "uid": uid,
            "used": usage.used_bytes,
            "measured_at": usage.measured_at,
            "breakdown": json.dumps(usage.used_by_source),
        },
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
