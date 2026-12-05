# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/db/core.py
# Responsibility:   Implements core.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Model danych i dostęp do bazy PostgreSQL (SQLAlchemy, asyncio).

Przechowywane są rozmowy, wiadomości w formacie Messages API, pliki,
zadania agenta (przebiegi), zdarzenia strumieniowane do interfejsu
oraz wywołania narzędzi.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    TypeDecorator,
    Uuid,
    event,
    inspect,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

JsonType = JSON().with_variant(JSONB(), "postgresql")
IdType = BigInteger().with_variant(Integer(), "sqlite")
SCHEMA_LOCK_ID = 7_314_225
_ADMIN_OWNER_TEXT = "00000000-0000-0000-0000-0000000000a1"
_PG_OWNER = f"UUID NOT NULL DEFAULT '{_ADMIN_OWNER_TEXT}'"
_SQLITE_OWNER = f"TEXT NOT NULL DEFAULT '{_ADMIN_OWNER_TEXT}'"
# Kolumny dodane do istniejących tabel po pierwszym wdrożeniu: (tabela, kolumna, typ PostgreSQL,
# typ SQLite). create_all nie zmienia istniejących tabel – te kolumny dodaje create_schema.
COLUMNS: list[tuple[str, str, str, str]] = [
    ("conversations", "meta", "JSONB NOT NULL DEFAULT '{}'::jsonb", "JSON NOT NULL DEFAULT '{}'"),
    # Pole zawiera właściciela wpisu. Domyślna wartość to konto administratora: istniejące rozmowy,
    # pliki powstały przed podziałem na konta i należą do niego.
    *(
        (table, "owner_id", _PG_OWNER, _SQLITE_OWNER)
        for table in ("conversations", "files", "pending_actions")
    ),
    # Pole zawiera powód zakończenia przebiegu przez serwer (brak kredytów, bezczynny agent).
    ("runs", "end_reason", "VARCHAR(30)", "VARCHAR(30)"),
    ("runs", "attempt", "INTEGER NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
    # Pole oznacza rozmowę incognito (nexus.incognito): jest poza listą, eksportem i bazą wiedzy, a
    # po końcu zostaje skasowana.
    ("conversations", "incognito", "BOOLEAN NOT NULL DEFAULT false", "BOOLEAN NOT NULL DEFAULT 0"),
]


def _sqlite_pragmas(connection: Any, _record: Any) -> None:
    cursor = connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=30000")
    cursor.close()


def _existing_columns(connection: Any) -> dict[str, set[str]]:
    inspector = inspect(connection)
    return {
        table: {column["name"] for column in inspector.get_columns(table)}
        for table in inspector.get_table_names()
    }


def utcnow() -> datetime:
    """Funkcja zwraca bieżący czas UTC ze strefą."""
    return datetime.now(UTC)


class UtcDateTime(TypeDecorator[datetime]):
    """Znacznik czasu zawsze ze strefą UTC (SQLite zwraca wartości bez strefy)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


class Base(DeclarativeBase):
    """Klasa jest klasą bazową modeli."""


# Stała wskazuje konto administratora serwera. Stały identyfikator, bo administrator nie ma wpisu
# w ``portal_users``, a jego rozmowy i pliki muszą mieć właściciela jak każde inne.
ADMIN_OWNER = uuid.UUID(_ADMIN_OWNER_TEXT)


class Setting(Base):
    """Model przechowuje ustawienie klucz–wartość (na przykład skrót hasła administratora)."""

    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utcnow)


class Conversation(Base):
    """Model opisuje rozmowę z asystentem."""

    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(Uuid, default=lambda: ADMIN_OWNER, index=True)
    title: Mapped[str] = mapped_column(String(200), default="Nowa rozmowa")
    claude_session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Pole zawiera ustawienia rozmowy zależne od modułu, na przykład {"mode": "code", "workspace":
    # "sklep"}.
    meta: Mapped[dict[str, Any]] = mapped_column(JsonType, default=dict)
    #: Rozmowa incognito: nie trafia na listę, do eksportu konta ani do bazy wiedzy, a po jawnym
    #: zakończeniu albo bezczynności znika razem z plikami (``nexus.incognito``).
    incognito: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utcnow)


class Message(Base):
    """Model opisuje wiadomość w formacie Messages API (lista bloków treści).

    ``kind`` rozróżnia wiadomość użytkownika (``user``), odpowiedź asystenta
    (``assistant``) i wyniki narzędzi (``tool_results``, rola ``user``).
    Historia jest wyłącznie dopisywana – wcześniejsze tury nie są zmieniane.
    """

    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(IdType, primary_key=True, autoincrement=True)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    role: Mapped[str] = mapped_column(String(20))
    kind: Mapped[str] = mapped_column(String(20))
    content: Mapped[list[dict[str, Any]]] = mapped_column(JsonType)
    meta: Mapped[dict[str, Any]] = mapped_column(JsonType, default=dict)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utcnow)


class StoredFile(Base):
    """Model opisuje plik przesłany przez użytkownika albo wytworzony przez narzędzie."""

    __tablename__ = "files"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    owner_id: Mapped[uuid.UUID] = mapped_column(Uuid, default=lambda: ADMIN_OWNER, index=True)
    origin: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(300))
    mime: Mapped[str] = mapped_column(String(150))
    size: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str] = mapped_column(String(64))
    storage_path: Mapped[str] = mapped_column(String(300))
    # Pole zawiera katalog w przestrzeni plików konta (nexus/models/pliki.py) i własną nazwę nadaną
    # przez użytkownika. Puste znaczy „nieuporządkowany” — plik i tak jest widoczny.
    directory_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(300), default="")
    meta: Mapped[dict[str, Any]] = mapped_column(JsonType, default=dict)
    indexed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utcnow)


class Run(Base):
    """Model opisuje przebieg agenta obsługujący jedną wiadomość użytkownika (zadanie w kolejce)."""

    __tablename__ = "runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    worker_id: Mapped[str] = mapped_column(String(100), default="")
    error: Mapped[str] = mapped_column(Text, default="")
    usage: Mapped[dict[str, Any]] = mapped_column(JsonType, default=dict)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(UtcDateTime(), nullable=True)
    heartbeat_at: Mapped[datetime | None] = mapped_column(UtcDateTime(), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(UtcDateTime(), nullable=True)
    #: Pole opisuje zakończenie przez serwer: „kredyty” (saldo wyczerpane) albo „bezczynnosc” (agent
    #: nic nie robił). Po sprzątaniu stanu pracy pole przyjmuje wartość „kredyty_sesja_usunieta”
    #: albo „kredyty_doladowane”.
    end_reason: Mapped[str | None] = mapped_column(String(30), nullable=True)
    #: Ile razy przebieg wrócił do kolejki po restarcie procesu roboczego (wznowienie sesji).
    attempt: Mapped[int] = mapped_column(Integer, default=0)


class RunEvent(Base):
    """Model opisuje zdarzenie przebiegu przekazywane do interfejsu (strumień SSE)."""

    __tablename__ = "run_events"
    __table_args__ = (Index("ix_run_events_run_seq", "run_id", "id"),)

    id: Mapped[int] = mapped_column(IdType, primary_key=True, autoincrement=True)
    run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("runs.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(40))
    data: Mapped[dict[str, Any]] = mapped_column(JsonType, default=dict)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utcnow)


class ToolCall(Base):
    """Model opisuje wywołanie narzędzia przez agenta (historia zadań)."""

    __tablename__ = "tool_calls"

    id: Mapped[int] = mapped_column(IdType, primary_key=True, autoincrement=True)
    run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("runs.id", ondelete="CASCADE"), index=True
    )
    tool_use_id: Mapped[str] = mapped_column(String(100), index=True)
    name: Mapped[str] = mapped_column(String(100))
    input: Mapped[dict[str, Any]] = mapped_column(JsonType, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="running")
    summary: Mapped[str] = mapped_column(Text, default="")
    output_file_ids: Mapped[list[str]] = mapped_column(JsonType, default=list)
    started_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utcnow)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)


class Database:
    """Klasa przechowuje silnik i fabrykę sesji bazy danych."""

    def __init__(self, url: str) -> None:
        sqlite = url.startswith("sqlite")
        # SQLite (testy, rozwój): kilka procesów pisze naraz – czekanie na blokadę i dziennik WAL.
        self.engine: AsyncEngine = create_async_engine(
            url, pool_pre_ping=True, connect_args={"timeout": 30} if sqlite else {}
        )
        if sqlite:
            event.listen(self.engine.sync_engine, "connect", _sqlite_pragmas)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)

    async def create_schema(self) -> None:
        """Tworzy brakujące tabele i kolumny; w PostgreSQL pod blokadą doradczą (API i worker)."""
        columns = COLUMNS
        async with self.engine.begin() as connection:
            postgres = connection.dialect.name == "postgresql"
            if postgres:
                await connection.execute(text(f"SELECT pg_advisory_xact_lock({SCHEMA_LOCK_ID})"))
            await connection.run_sync(Base.metadata.create_all)
            existing = await connection.run_sync(_existing_columns)
            for table, column, pg_type, sqlite_type in columns:
                if table in existing and column not in existing[table]:
                    await connection.execute(
                        text(
                            f"ALTER TABLE {table} ADD COLUMN {column} "
                            f"{pg_type if postgres else sqlite_type}"
                        )
                    )

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """Funkcja zwraca sesję z automatycznym zatwierdzeniem albo wycofaniem."""
        async with self.sessions() as session:
            try:
                yield session
                await session.commit()
            except BaseException:
                await session.rollback()
                raise

    async def close(self) -> None:
        """Zamyka pulę połączeń."""
        await self.engine.dispose()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
