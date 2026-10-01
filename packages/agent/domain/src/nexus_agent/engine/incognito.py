"""Rozmowy incognito: co je omija, kiedy znikają i jak są kasowane.

Rozmowa incognito działa jak każda inna (wiadomości, przebiegi, SSE, pliki w rozmowie), ale nie
pojawia się na liście rozmów, w eksporcie konta, w historii zadań ani w bazie wiedzy. Kończy ją
jawne ``DELETE /api/conversations/{id}`` albo bezczynność dłuższa niż
``Settings.incognito_bezczynnosc_min``: wtedy proces roboczy kasuje rozmowę, jej pliki z dysku
i zapis sesji CLI, z którego agent mógłby ją wznowić.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from sqlalchemy import delete, exists, func, select

from nexus.config import Settings
from nexus.db import Conversation, Database, Run, StoredFile, utcnow
from nexus.storage import FileStorage

logger = logging.getLogger("nexus.incognito")

#: Tytuł rozmowy incognito poza samą rozmową (zadania w toku, powiadomienia push).
TYTUL_ZASTEPCZY = "Rozmowa incognito"
#: Narzędzia agenta zapisujące do bazy wiedzy konta; w rozmowie incognito odmawiają.
NARZEDZIA_ZAPISU_WIEDZY = frozenset({"index_documents", "knowledge_save"})
ODMOWA_WIEDZY = (
    "Rozmowa incognito nie zapisuje niczego w bazie wiedzy. Jeśli użytkownik chce zachować materiał, "
    "niech zrobi to w zwykłej rozmowie."
)
AKTYWNE = ("queued", "running")


def zapis_do_wiedzy(narzedzie: str, argumenty: Mapping[str, Any] | None) -> bool:
    """Czy wywołanie narzędzia dopisuje coś do bazy wiedzy konta."""
    if narzedzie in NARZEDZIA_ZAPISU_WIEDZY:
        return True
    return narzedzie == "knowledge_notes" and str((argumenty or {}).get("action", "")) == "add"


def bez_incognito() -> Any:
    """Warunek SQL: plik nie należy do rozmowy incognito (pliki bez rozmowy przechodzą)."""
    return ~exists().where(Conversation.id == StoredFile.conversation_id, Conversation.incognito.is_(True))


def tytul(rozmowa: Conversation) -> str:
    """Tytuł do pokazania poza rozmową: incognito nie ujawnia treści pierwszej wiadomości."""
    return TYTUL_ZASTEPCZY if rozmowa.incognito else rozmowa.title


def usun_zapis_sesji_cli(settings: Settings, session_id: str | None) -> None:
    """Kasuje zapis sesji CLI rozmowy (agent nie wznowi z niego zakończonej rozmowy)."""
    if not session_id:
        return
    # Runner ciągnie za sobą piaskownicę i klienta CLI; serwer narzędzi MCP importuje ten moduł
    # tylko dla reguły bazy wiedzy, więc import zostaje w miejscu użycia.
    from nexus.agent.runner import usun_zapis_sesji

    usun_zapis_sesji(settings.claude_profile_dir, session_id)


async def usun_pliki_rozmowy(
    database: Database, storage: FileStorage, conversation_id: uuid.UUID
) -> list[uuid.UUID]:
    """Kasuje pliki rozmowy z dysku i z bazy; zwraca te, które były w bazie wiedzy.

    Pliki idą przed rozmową: klucz obcy ``files.conversation_id`` ma ``SET NULL``, więc po
    usunięciu rozmowy jej pliki zostałyby bez rozmowy i wróciłyby do modułu Pliki.
    """
    async with database.session() as session:
        pliki = (
            await session.scalars(select(StoredFile).where(StoredFile.conversation_id == conversation_id))
        ).all()
        for plik in pliki:
            storage.delete(plik)
        await session.execute(delete(StoredFile).where(StoredFile.conversation_id == conversation_id))
    return [plik.id for plik in pliki if plik.indexed]


async def usun_rozmowe(settings: Settings, database: Database, conversation_id: uuid.UUID) -> bool:
    """Kasuje bezczynną rozmowę incognito: pliki, zapis sesji CLI i samą rozmowę.

    Zwraca ``False``, gdy rozmowy już nie ma, nie jest incognito albo właśnie ruszyło w niej zadanie.
    """
    async with database.session() as session:
        rozmowa = await session.get(Conversation, conversation_id)
        trwa = await session.scalar(
            select(Run.id).where(Run.conversation_id == conversation_id, Run.status.in_(AKTYWNE)).limit(1)
        )
    if rozmowa is None or not rozmowa.incognito or trwa is not None:
        return False
    indeksowane = await usun_pliki_rozmowy(database, FileStorage(settings.files_dir), conversation_id)
    await asyncio.to_thread(usun_zapis_sesji_cli, settings, rozmowa.claude_session_id)
    async with database.session() as session:
        await session.execute(delete(Conversation).where(Conversation.id == conversation_id))
    if indeksowane:
        await asyncio.to_thread(_usun_z_wiedzy, settings, indeksowane)
    return True


def _usun_z_wiedzy(settings: Settings, pliki: list[uuid.UUID]) -> None:
    """Fragmenty plików w bazie wiedzy (narzędzia odmawiają indeksu, ale plik mógł przyjść z zewnątrz)."""
    from nexus.knowledge import KnowledgeBase

    try:
        baza = KnowledgeBase(
            settings.qdrant_url,
            settings.qdrant_collection,
            settings.embedding_model,
            settings.cache_dir / "fastembed",
        )
        for plik in pliki:
            baza.delete(plik)
    except Exception:  # noqa: BLE001 - niedostępna baza wiedzy nie wstrzymuje sprzątania
        logger.exception("Nie udało się usunąć z bazy wiedzy plików rozmowy incognito")


async def bezczynne(settings: Settings, database: Database) -> list[uuid.UUID]:
    """Rozmowy incognito bez wiadomości i bez trwającego albo świeżo zakończonego zadania.

    Ostatnia aktywność to późniejsza z chwil: ostatnia wiadomość (``updated_at``) i koniec
    ostatniego zadania — długie zadanie nie przesuwa ``updated_at``, a jego wynik nie może
    zniknąć w chwili, gdy przyszedł.
    """
    granica = utcnow() - timedelta(minutes=max(1, settings.incognito_bezczynnosc_min))
    koniec_zadan = (
        select(Run.conversation_id, func.max(Run.finished_at).label("koniec"))
        .group_by(Run.conversation_id)
        .subquery()
    )
    trwajace = select(Run.id).where(Run.conversation_id == Conversation.id, Run.status.in_(AKTYWNE))
    async with database.session() as session:
        wiersze = (
            await session.execute(
                select(Conversation.id)
                .outerjoin(koniec_zadan, koniec_zadan.c.conversation_id == Conversation.id)
                .where(
                    Conversation.incognito.is_(True),
                    Conversation.updated_at < granica,
                    (koniec_zadan.c.koniec.is_(None)) | (koniec_zadan.c.koniec < granica),
                    ~trwajace.exists(),
                )
                .limit(500)
            )
        ).all()
    return [wiersz[0] for wiersz in wiersze]


async def sprzataj_bezczynne(settings: Settings, database: Database) -> int:
    """Kasuje bezczynne rozmowy incognito wszystkich kont; zwraca liczbę usuniętych."""
    usuniete = 0
    for conversation_id in await bezczynne(settings, database):
        try:
            if await usun_rozmowe(settings, database, conversation_id):
                usuniete += 1
        except Exception:  # noqa: BLE001 - jedna rozmowa nie wstrzymuje pozostałych
            logger.exception("Błąd kasowania rozmowy incognito %s", conversation_id)
    return usuniete
