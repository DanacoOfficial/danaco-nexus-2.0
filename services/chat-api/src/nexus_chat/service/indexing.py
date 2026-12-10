# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/service/indexing.py
# Responsibility:   Implements indexing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Dokumenty `SearchDocument` wiadomości, grupy udostępnień rozmów i podglądy powiadomień.

Dokument wiadomości należy do autora (`user_id`), a pozostali członkowie widzą go przez grupę
`chat:conversation:<id>` w `acl.groups`. Podgląd powiadomienia skraca treść do 120 znaków
i odpowiada 404, gdy odbiorca nie widzi już wiadomości.
"""

from datetime import UTC, datetime
from typing import Any, Final

from nexus_api_contracts.problems import ProblemError
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_chat.repository import conversations as conversation_store
from nexus_chat.repository import indexing as store
from nexus_chat.repository import messages as message_store
from nexus_chat.repository.messages import Message

EXCERPT_CHARS: Final = 300
BODY_CHARS: Final = 16_000
PREVIEW_CHARS: Final = 120
DIRECT_TITLE: Final = "Rozmowa bezpośrednia"
REQUEST_TITLE: Final = "Prośba o rozmowę"


def group_key(conversation_id: str) -> str:
    return f"chat:conversation:{conversation_id}"


def _utc(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _title(title: str | None, kind: str) -> str:
    return (title or DIRECT_TITLE)[:500] if kind == "group" else DIRECT_TITLE


def document(message: Message, title: str | None, kind: str) -> dict[str, Any]:
    """Funkcja zamienia wiadomość na `SearchDocument` (`schema_version` 1)."""
    changed = message.edited_at or message.created_at
    return {
        "schema_version": 1,
        "user_id": message.sender_id,
        "source": "chat",
        "source_id": message.id,
        "kind": "message",
        "title": _title(title, kind),
        "body_excerpt": message.body[:EXCERPT_CHARS],
        "body_text": message.body[:BODY_CHARS],
        "people": [],
        "created_at": _utc(message.created_at),
        "updated_at": _utc(changed),
        "deep_link": f"/c/{message.conversation_id}?seq={message.seq}",
        "acl": {"users": [], "orgs": [], "groups": [group_key(message.conversation_id)]},
        "facets": {"conversation_id": message.conversation_id},
        "source_version": changed.isoformat(),
        "sensitivity": "normal",
    }


async def message_document(session: AsyncSession, message_id: str, user_id: str) -> dict[str, Any]:
    """Funkcja zwraca dokument wiadomości autora `user_id`; wiadomość cudza, usunięta albo
    nieistniejąca daje 404."""
    message = await message_store.get(session, message_id)
    if message is None or message.sender_id != user_id or message.deleted_at is not None:
        raise ProblemError("not-found", "Nie ma takiej wiadomości.")
    header = await store.conversation_header(session, message.conversation_id)
    assert header is not None
    return document(message, *header)


async def authored_documents(
    session: AsyncSession, user_id: str, after_id: str | None, limit: int
) -> list[dict[str, Any]]:
    found = await store.authored(session, user_id, after_id, limit)
    return [document(message, title, kind) for message, title, kind in found]


async def group_keys(session: AsyncSession, user_id: str) -> list[str]:
    return [group_key(item) for item in await store.group_keys(session, user_id)]


async def group_pairs(
    session: AsyncSession, after: tuple[str, str] | None, limit: int
) -> list[tuple[str, str]]:
    return await store.group_pairs(session, after, limit)


async def message_preview(
    session: AsyncSession, message_id: str, user_id: str
) -> tuple[Message, str]:
    """Funkcja zwraca wiadomość i tytuł podglądu, gdy odbiorca nadal ją widzi."""
    message = await message_store.get(session, message_id)
    if message is None or not await store.visible_to(session, message, user_id):
        raise ProblemError("not-found", "Nie ma takiej wiadomości.")
    header = await store.conversation_header(session, message.conversation_id)
    assert header is not None
    return message, _title(*header)[:PREVIEW_CHARS]


async def require_request(session: AsyncSession, conversation_id: str, user_id: str) -> None:
    """Funkcja potwierdza, że konto jest adresatem otwartej prośby o rozmowę; inaczej 404."""
    member = await conversation_store.member(session, conversation_id, user_id)
    if member is None or member.state != "request":
        raise ProblemError("not-found", "Nie ma takiej prośby o rozmowę.")


def preview_body(message: Message) -> str:
    text = " ".join(message.body.split())
    return text if len(text) <= PREVIEW_CHARS else text[: PREVIEW_CHARS - 1] + "…"


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
