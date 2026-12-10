# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/incognito.py
# Responsibility:   Implements incognito.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Rozmowy incognito: co je omija, kiedy znikają i jak są kasowane.

Rozmowa incognito działa jak każda inna (wiadomości, przebiegi, SSE, pliki w rozmowie), ale nie
pojawia się na liście rozmów, w eksporcie konta, w historii zadań ani w bazie wiedzy. Kończy ją
jawne ``DELETE /api/agent/v1/conversations/{id}`` albo bezczynność dłuższa niż
``Settings.incognito_idle_min``: wtedy proces roboczy kasuje rozmowę, jej pliki z dysku
i zapis sesji CLI, z którego agent mógłby ją wznowić.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import delete, exists, select

from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Run, StoredFile, utcnow
from nexus_agent.storage import FileStorage

logger = logging.getLogger("nexus_agent.engine.incognito")

#: Stała zawiera tytuł rozmowy incognito poza samą rozmową (zadania w toku, powiadomienia push).
PLACEHOLDER_TITLE = "Rozmowa incognito"
#: Narzędzia agenta zapisujące do bazy wiedzy konta; w rozmowie incognito odmawiają.
KNOWLEDGE_WRITE_TOOLS = frozenset({"index_documents", "knowledge_save"})
KNOWLEDGE_REFUSAL = "Rozmowa incognito nie zapisuje niczego w bazie wiedzy. Jeśli użytkownik chce \
zachować \
materiał, niech zrobi to w zwykłej rozmowie."
ACTIVE = ("queued", "running")


def write_to_knowledge(tool: str, arguments: Mapping[str, Any] | None) -> bool:
    """Czy wywołanie narzędzia dopisuje coś do bazy wiedzy konta."""
    if tool in KNOWLEDGE_WRITE_TOOLS:
        return True
    return tool == "knowledge_notes" and str((arguments or {}).get("action", "")) == "add"


def without_incognito() -> Any:
    """Warunek SQL: plik nie należy do rozmowy incognito (pliki bez rozmowy przechodzą)."""
    return ~exists().where(
        Conversation.id == StoredFile.conversation_id, Conversation.incognito.is_(True)
    )


def title(conversation: Conversation) -> str:
    """Tytuł do pokazania poza rozmową: incognito nie ujawnia treści pierwszej wiadomości."""
    return PLACEHOLDER_TITLE if conversation.incognito else conversation.title


def delete_cli_session_write(settings: Settings, session_id: str | None) -> None:
    """Kasuje zapis sesji CLI rozmowy (agent nie wznowi z niego zakończonej rozmowy)."""
    if not session_id:
        return
    # Runner ciągnie za sobą piaskownicę i klienta CLI; serwer narzędzi MCP importuje ten moduł
    # tylko dla reguły bazy wiedzy, więc import zostaje w miejscu użycia.
    from nexus_agent.engine.cli_sessions import delete_session_write

    delete_session_write(settings.claude_profile_dir, session_id)


async def delete_conversation_files(
    database: Database, storage: FileStorage, conversation_id: uuid.UUID
) -> list[uuid.UUID]:
    """Kasuje pliki rozmowy z dysku i z bazy; zwraca te, które były w bazie wiedzy.

    Pliki idą przed rozmową: klucz obcy ``files.conversation_id`` ma ``SET NULL``, więc po
    usunięciu rozmowy jej pliki zostałyby bez rozmowy i wróciłyby do modułu Pliki.
    """
    async with database.session() as session:
        files = (
            await session.scalars(
                select(StoredFile).where(StoredFile.conversation_id == conversation_id)
            )
        ).all()
        for file in files:
            storage.delete(file)
        await session.execute(
            delete(StoredFile).where(StoredFile.conversation_id == conversation_id)
        )
    return [file.id for file in files if file.indexed]


async def delete_conversation(
    settings: Settings, database: Database, conversation_id: uuid.UUID
) -> bool:
    """Kasuje bezczynną rozmowę incognito: pliki, zapis sesji CLI i samą rozmowę.

    Warunek bezczynności sprawdza sam ``DELETE`` w tej samej transakcji co usunięcie wierszy plików:
    wiadomość wysłana tuż przed sprzątaniem cofa całość i rozmowa zostaje. Pliki z dysku i zapis
    sesji CLI znikają dopiero po zatwierdzeniu. Zwraca ``False``, gdy rozmowy nie skasowano.
    """
    boundary = _boundary(settings)
    async with database.sessions() as session:
        conversation = await session.get(Conversation, conversation_id)
        if conversation is None or not conversation.incognito:
            return False
        files = (
            await session.scalars(
                select(StoredFile).where(StoredFile.conversation_id == conversation_id)
            )
        ).all()
        await session.execute(
            delete(StoredFile).where(StoredFile.conversation_id == conversation_id)
        )
        result = await session.execute(
            delete(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.incognito.is_(True),
                *_without_activity(boundary),
            )
        )
        if not result.rowcount:
            await session.rollback()
            return False
        await session.commit()
    store = FileStorage(settings.files_dir)
    for file in files:
        store.delete(file)
    await asyncio.to_thread(delete_cli_session_write, settings, conversation.claude_session_id)
    indexed = [file.id for file in files if file.indexed]
    if indexed:
        await asyncio.to_thread(_delete_from_knowledge, settings, indexed)
    return True


def _delete_from_knowledge(settings: Settings, files: list[uuid.UUID]) -> None:
    """Fragmenty plików w bazie wiedzy (narzędzia odmawiają indeksu, ale plik mógł przyjść z
    zewnątrz)."""
    from nexus_agent.knowledge import KnowledgeBase

    try:
        database = KnowledgeBase(
            settings.qdrant_url,
            settings.qdrant_collection,
            settings.embedding_model,
            settings.cache_dir / "fastembed",
        )
        for file in files:
            database.delete(file)
    except Exception:
        logger.exception("Nie udało się usunąć z bazy wiedzy plików rozmowy incognito")


def _boundary(settings: Settings) -> datetime:
    return utcnow() - timedelta(minutes=max(1, settings.incognito_idle_min))


def _without_activity(boundary: datetime) -> list[Any]:
    """Funkcja zwraca warunki SQL bezczynnej rozmowy: bez wiadomości, bez zadania w toku i bez
    świeżo zakończonego.

    Ostatnia aktywność to późniejsza z chwil: ostatnia wiadomość (``updated_at``) i koniec
    ostatniego zadania — długie zadanie nie przesuwa ``updated_at``, a jego wynik nie może
    zniknąć w chwili, gdy przyszedł.
    """
    tasks = select(Run.id).where(Run.conversation_id == Conversation.id)
    return [
        Conversation.updated_at < boundary,
        ~tasks.where(Run.status.in_(ACTIVE)).exists(),
        ~tasks.where(Run.finished_at >= boundary).exists(),
    ]


async def idle(settings: Settings, database: Database) -> list[uuid.UUID]:
    """Funkcja zwraca bezczynne rozmowy incognito wszystkich kont (najwyżej 500 na krok)."""
    async with database.session() as session:
        rows = await session.scalars(
            select(Conversation.id)
            .where(Conversation.incognito.is_(True), *_without_activity(_boundary(settings)))
            .limit(500)
        )
        return list(rows.all())


async def cleanup_idle(settings: Settings, database: Database) -> int:
    """Kasuje bezczynne rozmowy incognito wszystkich kont; zwraca liczbę usuniętych."""
    deleted = 0
    for conversation_id in await idle(settings, database):
        try:
            if await delete_conversation(settings, database, conversation_id):
                deleted += 1
        except Exception:
            logger.exception("Błąd kasowania rozmowy incognito %s", conversation_id)
    return deleted

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
