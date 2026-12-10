# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/files/uploads.py
# Responsibility:   Stores upload sessions of chunked uploads in PostgreSQL.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Sesje przesyłania kawałkami w tabeli ``app.upload_sessions``.

Sesja należy do jednego konta (``sub``) i wygasa po ``SESSION_LIFETIME``. Liczba kawałków wynika
z rozmiaru pliku i rozmiaru kawałka; każdy kawałek oprócz ostatniego ma dokładnie
``chunk_size`` bajtów.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

#: Sesja przesyłania wygasa po tym czasie od startu.
SESSION_LIFETIME: Final = timedelta(hours=24)

_INSERT: Final = text(
    "INSERT INTO app.upload_sessions (upload_id, sub, path, size_bytes, chunk_size, expires_at) "
    "VALUES (:upload_id, :sub, :path, :size_bytes, :chunk_size, :expires_at)"
)
_SELECT: Final = text(
    "SELECT upload_id, sub, path, size_bytes, chunk_size, expires_at "
    "FROM app.upload_sessions WHERE upload_id = :upload_id AND sub = :sub"
)
_DELETE: Final = text("DELETE FROM app.upload_sessions WHERE upload_id = :upload_id")
_EXPIRED: Final = text(
    "DELETE FROM app.upload_sessions WHERE sub = :sub AND expires_at <= :now RETURNING upload_id"
)


@dataclass(frozen=True)
class UploadSession:
    """Klasa opisuje sesję przesyłania kawałkami."""

    upload_id: uuid.UUID
    sub: str
    path: str
    size_bytes: int
    chunk_size: int
    expires_at: datetime

    @property
    def chunk_count(self) -> int:
        """Właściwość zwraca liczbę kawałków; pusty plik ma jeden pusty kawałek."""
        return max(1, -(-self.size_bytes // self.chunk_size))

    def expected_size(self, number: int) -> int:
        """Metoda zwraca wymagany rozmiar kawałka ``number`` (od 1)."""
        if number < self.chunk_count:
            return self.chunk_size
        return self.size_bytes - self.chunk_size * (self.chunk_count - 1)

    def expired(self, now: datetime) -> bool:
        """Metoda sprawdza, czy sesja wygasła w chwili ``now``."""
        return self.expires_at <= now


class UploadStore:
    """Klasa zapisuje, odczytuje i usuwa sesje przesyłania."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def create(
        self, sub: str, path: str, size_bytes: int, chunk_size: int, now: datetime
    ) -> UploadSession:
        """Metoda zakłada sesję i zwraca ją z nowym identyfikatorem."""
        created = UploadSession(
            upload_id=uuid.uuid4(),
            sub=sub,
            path=path,
            size_bytes=size_bytes,
            chunk_size=chunk_size,
            expires_at=now + SESSION_LIFETIME,
        )
        async with self._sessions() as session, session.begin():
            await session.execute(
                _INSERT,
                {
                    "upload_id": created.upload_id,
                    "sub": sub,
                    "path": path,
                    "size_bytes": size_bytes,
                    "chunk_size": chunk_size,
                    "expires_at": created.expires_at,
                },
            )
        return created

    async def get(self, sub: str, upload_id: uuid.UUID) -> UploadSession | None:
        """Metoda zwraca sesję konta ``sub``; sesja innego konta daje ``None``."""
        async with self._sessions() as session:
            row = (await session.execute(_SELECT, {"upload_id": upload_id, "sub": sub})).first()
        if row is None:
            return None
        return UploadSession(
            upload_id=row.upload_id,
            sub=row.sub,
            path=row.path,
            size_bytes=row.size_bytes,
            chunk_size=row.chunk_size,
            expires_at=row.expires_at.astimezone(UTC),
        )

    async def delete(self, upload_id: uuid.UUID) -> None:
        """Metoda usuwa sesję."""
        async with self._sessions() as session, session.begin():
            await session.execute(_DELETE, {"upload_id": upload_id})

    async def remove_expired(self, sub: str, now: datetime) -> list[uuid.UUID]:
        """Metoda usuwa przeterminowane sesje konta i zwraca ich identyfikatory."""
        async with self._sessions() as session, session.begin():
            rows = (await session.execute(_EXPIRED, {"sub": sub, "now": now})).all()
        return [row.upload_id for row in rows]


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
