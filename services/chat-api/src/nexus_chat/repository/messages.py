# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/repository/messages.py
# Responsibility:   Implements messages.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapytania SQL wiadomości: zapis z numerem `seq`, historia, edycja, nagrobki i ukrycie u siebie."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class Message:
    """Klasa opisuje wiersz `chat_messages`."""

    id: str
    conversation_id: str
    seq: int
    sender_id: str
    client_msg_id: str
    kind: str
    body: str
    reply_to_id: str | None
    mentions: list[str]
    created_at: datetime
    edited_at: datetime | None
    deleted_at: datetime | None


_COLUMNS = (
    "m.id::text, m.conversation_id::text, m.seq, m.sender_id, m.client_msg_id::text, m.kind, "
    "m.body, m.reply_to_id::text, m.mentions, m.created_at, m.edited_at, m.deleted_at"
)


def _message(row: Any) -> Message:
    return Message(*row)


async def insert(session: AsyncSession, message: Message) -> None:
    await session.execute(
        text(
            "INSERT INTO app.chat_messages (id, conversation_id, seq, sender_id, client_msg_id, "
            "kind, body, reply_to_id, mentions) VALUES (:id, :c, :seq, :sender, :client, :kind, "
            ":body, :reply, :mentions)"
        ),
        {
            "id": message.id,
            "c": message.conversation_id,
            "seq": message.seq,
            "sender": message.sender_id,
            "client": message.client_msg_id,
            "kind": message.kind,
            "body": message.body,
            "reply": message.reply_to_id,
            "mentions": message.mentions,
        },
    )


async def by_client_id(session: AsyncSession, sender_id: str, client_msg_id: str) -> Message | None:
    row = (
        await session.execute(
            text(
                f"SELECT {_COLUMNS} FROM app.chat_messages m "
                "WHERE m.sender_id = :s AND m.client_msg_id = :c"
            ),
            {"s": sender_id, "c": client_msg_id},
        )
    ).first()
    return None if row is None else _message(row)


async def get(session: AsyncSession, message_id: str, *, lock: bool = False) -> Message | None:
    suffix = " FOR UPDATE" if lock else ""
    row = (
        await session.execute(
            text(f"SELECT {_COLUMNS} FROM app.chat_messages m WHERE m.id = :id{suffix}"),
            {"id": message_id},
        )
    ).first()
    return None if row is None else _message(row)


async def history(
    session: AsyncSession,
    conversation_id: str,
    viewer: str,
    first_visible_seq: int,
    before_seq: int | None,
    after_seq: int | None,
    limit: int,
) -> list[Message]:
    """Funkcja zwraca wiadomości widoczne dla `viewer` rosnąco według `seq`."""
    conditions = ["m.conversation_id = :c", "m.seq >= :first"]
    params: dict[str, Any] = {
        "c": conversation_id,
        "first": first_visible_seq,
        "viewer": viewer,
        "limit": limit,
    }
    if before_seq is not None:
        conditions.append("m.seq < :before")
        params["before"] = before_seq
    if after_seq is not None:
        conditions.append("m.seq > :after")
        params["after"] = after_seq
    order = "ASC" if after_seq is not None else "DESC"
    rows = await session.execute(
        text(
            f"SELECT {_COLUMNS} FROM app.chat_messages m WHERE {' AND '.join(conditions)} "
            "AND NOT EXISTS (SELECT 1 FROM app.chat_hidden_messages h WHERE h.message_id = m.id "
            f"AND h.user_id = :viewer) ORDER BY m.seq {order} LIMIT :limit"
        ),
        params,
    )
    found = [_message(row) for row in rows]
    return sorted(found, key=lambda message: message.seq)


async def edit(session: AsyncSession, message_id: str, body: str) -> None:
    await session.execute(
        text("UPDATE app.chat_messages SET body = :body, edited_at = now() WHERE id = :id"),
        {"id": message_id, "body": body},
    )


async def tombstone(session: AsyncSession, message_id: str) -> None:
    """Funkcja zamienia wiadomość w nagrobek: treść i wzmianki znikają, numer `seq` zostaje."""
    await session.execute(
        text(
            "UPDATE app.chat_messages SET body = '', mentions = '{}', deleted_at = now() "
            "WHERE id = :id"
        ),
        {"id": message_id},
    )


async def hide(session: AsyncSession, message_id: str, user_id: str) -> None:
    await session.execute(
        text(
            "INSERT INTO app.chat_hidden_messages (message_id, user_id) VALUES (:m, :u) "
            "ON CONFLICT DO NOTHING"
        ),
        {"m": message_id, "u": user_id},
    )


async def last_message(session: AsyncSession, conversation_id: str) -> Message | None:
    row = (
        await session.execute(
            text(
                f"SELECT {_COLUMNS} FROM app.chat_messages m WHERE m.conversation_id = :c "
                "ORDER BY m.seq DESC LIMIT 1"
            ),
            {"c": conversation_id},
        )
    ).first()
    return None if row is None else _message(row)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
