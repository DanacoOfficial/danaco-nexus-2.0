# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/repository/indexing.py
# Responsibility:   Implements indexing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapytania SQL dla indeksu Nexus Search i podglądów powiadomień: wiadomości autora, grupy
udostępnień rozmów i widoczność wiadomości dla odbiorcy."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_chat.repository.messages import Message

_COLUMNS = (
    "m.id::text, m.conversation_id::text, m.seq, m.sender_id, m.client_msg_id::text, m.kind, "
    "m.body, m.reply_to_id::text, m.mentions, m.created_at, m.edited_at, m.deleted_at"
)


async def authored(
    session: AsyncSession, sender_id: str, after_id: str | None, limit: int
) -> list[tuple[Message, str | None, str]]:
    """Funkcja zwraca nieusunięte wiadomości autora rosnąco według identyfikatora (UUIDv7) razem
    z tytułem i rodzajem rozmowy."""
    rows = await session.execute(
        text(
            f"SELECT {_COLUMNS}, c.title, c.kind FROM app.chat_messages m "
            "JOIN app.chat_conversations c ON c.id = m.conversation_id "
            "WHERE m.sender_id = :s AND m.deleted_at IS NULL "
            "AND (CAST(:after AS uuid) IS NULL OR m.id > CAST(:after AS uuid)) "
            "ORDER BY m.id LIMIT :limit"
        ),
        {"s": sender_id, "after": after_id, "limit": limit},
    )
    return [(Message(*row[:12]), row[12], row[13]) for row in rows]


async def conversation_header(
    session: AsyncSession, conversation_id: str
) -> tuple[str | None, str] | None:
    """Funkcja zwraca tytuł i rodzaj rozmowy albo `None`, gdy rozmowy nie ma."""
    row = (
        await session.execute(
            text("SELECT title, kind FROM app.chat_conversations WHERE id = :c"),
            {"c": conversation_id},
        )
    ).first()
    return None if row is None else (row[0], row[1])


async def visible_to(session: AsyncSession, message: Message, user_id: str) -> bool:
    """Funkcja sprawdza, czy aktywny członek albo adresat prośby widzi wiadomość: bez nagrobka,
    od chwili dołączenia i bez ukrycia u siebie."""
    value = await session.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM app.chat_members mb WHERE mb.conversation_id = :c "
            "AND mb.user_id = :u AND mb.state IN ('active', 'request') "
            "AND mb.first_visible_seq <= :seq) AND NOT EXISTS (SELECT 1 FROM "
            "app.chat_hidden_messages h WHERE h.message_id = :m AND h.user_id = :u)"
        ),
        {"c": message.conversation_id, "u": user_id, "seq": message.seq, "m": message.id},
    )
    return bool(value) and message.deleted_at is None


async def group_keys(session: AsyncSession, user_id: str) -> list[str]:
    """Funkcja zwraca identyfikatory rozmów, w których konto jest aktywnym członkiem."""
    rows = await session.execute(
        text(
            "SELECT conversation_id::text FROM app.chat_members WHERE user_id = :u "
            "AND state = 'active' ORDER BY conversation_id"
        ),
        {"u": user_id},
    )
    return [row[0] for row in rows]


async def group_pairs(
    session: AsyncSession, after: tuple[str, str] | None, limit: int
) -> list[tuple[str, str]]:
    """Funkcja zwraca pary (rozmowa, aktywny członek) rosnąco według rozmowy i konta."""
    params: dict[str, Any] = {"limit": limit, "c": None, "u": None}
    if after is not None:
        params.update(c=after[0], u=after[1])
    rows = await session.execute(
        text(
            "SELECT conversation_id::text, user_id FROM app.chat_members WHERE state = 'active' "
            "AND (CAST(:c AS uuid) IS NULL OR (conversation_id, user_id) > "
            "(CAST(:c AS uuid), CAST(:u AS text))) ORDER BY conversation_id, user_id LIMIT :limit"
        ),
        params,
    )
    return [(row[0], row[1]) for row in rows]


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
