# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/repository/conversations.py
# Responsibility:   Implements conversations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapytania SQL rozmów, członkostwa, kursorów odczytu i blokad (schemat `app`)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class Conversation:
    """Klasa opisuje wiersz `chat_conversations`."""

    id: str
    kind: str
    title: str | None
    created_by: str
    created_at: datetime
    last_seq: int
    last_message_at: datetime | None
    closed_at: datetime | None
    version: int


@dataclass(frozen=True)
class Member:
    """Klasa opisuje wiersz `chat_members`."""

    conversation_id: str
    user_id: str
    role: str
    state: str
    joined_at: datetime
    first_visible_seq: int
    muted_until: datetime | None
    notify_level: str
    archived_at: datetime | None
    hidden_at: datetime | None


_CONVERSATION_COLUMNS = (
    "id::text, kind, title, created_by, created_at, last_seq, last_message_at, closed_at, version"
)
_MEMBER_COLUMNS = (
    "conversation_id::text, user_id, role, state, joined_at, first_visible_seq, muted_until, "
    "notify_level, archived_at, hidden_at"
)


def _conversation(row: Any) -> Conversation:
    return Conversation(*row)


def _member(row: Any) -> Member:
    return Member(*row)


async def insert(
    session: AsyncSession,
    conversation_id: str,
    kind: str,
    title: str | None,
    created_by: str,
    direct_key: str | None,
) -> None:
    await session.execute(
        text(
            "INSERT INTO app.chat_conversations (id, kind, title, created_by, direct_key) "
            "VALUES (:id, :kind, :title, :created_by, :direct_key)"
        ),
        {
            "id": conversation_id,
            "kind": kind,
            "title": title,
            "created_by": created_by,
            "direct_key": direct_key,
        },
    )


async def by_direct_key(session: AsyncSession, direct_key: str) -> Conversation | None:
    row = (
        await session.execute(
            text(
                f"SELECT {_CONVERSATION_COLUMNS} FROM app.chat_conversations "
                "WHERE direct_key = :key"
            ),
            {"key": direct_key},
        )
    ).first()
    return None if row is None else _conversation(row)


async def get(
    session: AsyncSession, conversation_id: str, *, lock: bool = False
) -> Conversation | None:
    suffix = " FOR UPDATE" if lock else ""
    row = (
        await session.execute(
            text(
                f"SELECT {_CONVERSATION_COLUMNS} FROM app.chat_conversations WHERE id = :id{suffix}"
            ),
            {"id": conversation_id},
        )
    ).first()
    return None if row is None else _conversation(row)


async def update_title(session: AsyncSession, conversation_id: str, title: str) -> None:
    await session.execute(
        text(
            "UPDATE app.chat_conversations SET title = :title, version = version + 1 WHERE id = :id"
        ),
        {"id": conversation_id, "title": title},
    )


async def close(session: AsyncSession, conversation_id: str) -> None:
    await session.execute(
        text(
            "UPDATE app.chat_conversations SET closed_at = now(), version = version + 1 "
            "WHERE id = :id"
        ),
        {"id": conversation_id},
    )


async def next_seq(session: AsyncSession, conversation_id: str) -> int:
    """Funkcja rezerwuje kolejny numer wiadomości rozmowy; blokada wiersza szereguje wysyłki."""
    value = await session.scalar(
        text(
            "UPDATE app.chat_conversations SET last_seq = last_seq + 1, last_message_at = now() "
            "WHERE id = :id RETURNING last_seq"
        ),
        {"id": conversation_id},
    )
    return int(value)


async def add_member(
    session: AsyncSession,
    conversation_id: str,
    user_id: str,
    role: str,
    state: str,
    first_visible_seq: int,
) -> None:
    await session.execute(
        text(
            "INSERT INTO app.chat_members (conversation_id, user_id, role, state, first_visible_seq) "
            "VALUES (:c, :u, :role, :state, :seq) "
            "ON CONFLICT (conversation_id, user_id) DO UPDATE SET role = EXCLUDED.role, "
            "state = EXCLUDED.state, joined_at = now(), left_at = NULL, hidden_at = NULL, "
            "first_visible_seq = EXCLUDED.first_visible_seq"
        ),
        {
            "c": conversation_id,
            "u": user_id,
            "role": role,
            "state": state,
            "seq": first_visible_seq,
        },
    )


async def member(session: AsyncSession, conversation_id: str, user_id: str) -> Member | None:
    row = (
        await session.execute(
            text(
                f"SELECT {_MEMBER_COLUMNS} FROM app.chat_members "
                "WHERE conversation_id = :c AND user_id = :u"
            ),
            {"c": conversation_id, "u": user_id},
        )
    ).first()
    return None if row is None else _member(row)


async def members(session: AsyncSession, conversation_id: str) -> list[Member]:
    rows = await session.execute(
        text(
            f"SELECT {_MEMBER_COLUMNS} FROM app.chat_members WHERE conversation_id = :c "
            "AND state IN ('active', 'request') ORDER BY joined_at, user_id"
        ),
        {"c": conversation_id},
    )
    return [_member(row) for row in rows]


async def set_member_state(
    session: AsyncSession, conversation_id: str, user_id: str, state: str
) -> None:
    left = "now()" if state in ("left", "removed") else "NULL"
    await session.execute(
        text(
            f"UPDATE app.chat_members SET state = :state, left_at = {left} "
            "WHERE conversation_id = :c AND user_id = :u"
        ),
        {"c": conversation_id, "u": user_id, "state": state},
    )


async def set_role(session: AsyncSession, conversation_id: str, user_id: str, role: str) -> None:
    await session.execute(
        text(
            "UPDATE app.chat_members SET role = :role WHERE conversation_id = :c AND user_id = :u"
        ),
        {"c": conversation_id, "u": user_id, "role": role},
    )


async def update_membership(
    session: AsyncSession, conversation_id: str, user_id: str, changes: dict[str, Any]
) -> None:
    """Funkcja zapisuje własne ustawienia członka; klucze `changes` pochodzą z listy w usłudze."""
    assignments = ", ".join(f"{column} = :{column}" for column in changes)
    await session.execute(
        text(
            f"UPDATE app.chat_members SET {assignments} WHERE conversation_id = :c AND user_id = :u"
        ),
        {"c": conversation_id, "u": user_id, **changes},
    )


async def unhide_for_recipients(session: AsyncSession, conversation_id: str) -> None:
    await session.execute(
        text(
            "UPDATE app.chat_members SET hidden_at = NULL WHERE conversation_id = :c "
            "AND hidden_at IS NOT NULL"
        ),
        {"c": conversation_id},
    )


async def count_members(session: AsyncSession, conversation_id: str) -> int:
    value = await session.scalar(
        text(
            "SELECT count(*) FROM app.chat_members WHERE conversation_id = :c "
            "AND state IN ('active', 'request')"
        ),
        {"c": conversation_id},
    )
    return int(value or 0)


PREVIEW_LENGTH = 140
"""Stała podaje największą liczbę znaków podglądu ostatniej wiadomości na liście rozmów."""

_LIST = """
SELECT c.id::text, c.kind, c.title, c.last_seq, c.last_message_at, c.created_at, c.closed_at,
       m.role, m.state, m.muted_until, m.notify_level, m.archived_at,
       COALESCE(r.last_read_seq, 0) AS last_read_seq,
       (SELECT count(*) FROM app.chat_messages x
         WHERE x.conversation_id = c.id AND x.seq > COALESCE(r.last_read_seq, 0)
           AND x.seq >= m.first_visible_seq AND x.sender_id <> :me AND x.deleted_at IS NULL)
         AS unread,
       (SELECT array_agg(o.user_id ORDER BY o.joined_at) FROM app.chat_members o
         WHERE o.conversation_id = c.id AND o.state IN ('active', 'request')) AS member_ids,
       COALESCE(c.last_message_at, c.created_at) AS sort_at,
       lm.sender_id AS last_sender_id, lm.kind AS last_kind, lm.preview AS last_preview,
       lm.deleted_at AS last_deleted_at
  FROM app.chat_members m
  JOIN app.chat_conversations c ON c.id = m.conversation_id
  LEFT JOIN app.chat_read_cursors r ON r.conversation_id = c.id AND r.user_id = m.user_id
  LEFT JOIN LATERAL (
       SELECT x.sender_id, x.kind, left(x.body, :preview_length) AS preview, x.deleted_at
         FROM app.chat_messages x
        WHERE x.conversation_id = c.id AND x.seq >= m.first_visible_seq
          AND NOT EXISTS (SELECT 1 FROM app.chat_hidden_messages h
                           WHERE h.message_id = x.id AND h.user_id = :me)
        ORDER BY x.seq DESC
        LIMIT 1) lm ON true
 WHERE m.user_id = :me AND m.state IN ('active', 'request')
   AND (CAST(:only_id AS uuid) IS NULL OR c.id = CAST(:only_id AS uuid))
   AND (CAST(:only_id AS uuid) IS NOT NULL OR m.hidden_at IS NULL)
   AND (CAST(:before_at AS timestamptz) IS NULL
        OR (COALESCE(c.last_message_at, c.created_at), c.id) < (:before_at, CAST(:before_id AS uuid)))
 ORDER BY sort_at DESC, c.id DESC
 LIMIT :limit
"""


async def list_for_user(
    session: AsyncSession,
    user_id: str,
    before: tuple[datetime, str] | None,
    limit: int,
    only_id: str | None = None,
) -> list[dict[str, Any]]:
    """Funkcja zwraca rozmowy członka od najnowszej aktywności z liczbą nieprzeczytanych;
    `only_id` zawęża wynik do jednej rozmowy (także ukrytej)."""
    before_at, before_id = before if before is not None else (None, None)
    rows = await session.execute(
        text(_LIST),
        {
            "me": user_id,
            "before_at": before_at,
            "before_id": before_id,
            "limit": limit,
            "only_id": only_id,
            "preview_length": PREVIEW_LENGTH,
        },
    )
    return [dict(row._mapping) for row in rows]


async def read_cursor(session: AsyncSession, conversation_id: str, user_id: str) -> int:
    value = await session.scalar(
        text(
            "SELECT last_read_seq FROM app.chat_read_cursors "
            "WHERE conversation_id = :c AND user_id = :u"
        ),
        {"c": conversation_id, "u": user_id},
    )
    return int(value or 0)


async def advance_read(session: AsyncSession, conversation_id: str, user_id: str, seq: int) -> bool:
    """Funkcja przesuwa kursor odczytu wyłącznie do przodu; zwraca `True`, gdy kursor się zmienił."""
    result = await session.execute(
        text(
            "INSERT INTO app.chat_read_cursors (conversation_id, user_id, last_read_seq, "
            "last_delivered_seq) VALUES (:c, :u, :seq, :seq) "
            "ON CONFLICT (conversation_id, user_id) DO UPDATE SET "
            "last_read_seq = EXCLUDED.last_read_seq, "
            "last_delivered_seq = GREATEST(app.chat_read_cursors.last_delivered_seq, "
            "EXCLUDED.last_read_seq), updated_at = now() "
            "WHERE app.chat_read_cursors.last_read_seq < EXCLUDED.last_read_seq"
        ),
        {"c": conversation_id, "u": user_id, "seq": seq},
    )
    return bool(getattr(result, "rowcount", 0))


async def peers(session: AsyncSession, sub: str) -> list[str]:
    """Funkcja zwraca konta, z którymi `sub` ma wspólną aktywną rozmowę."""
    rows = await session.execute(
        text(
            "SELECT DISTINCT other.user_id FROM app.chat_members own "
            "JOIN app.chat_members other ON other.conversation_id = own.conversation_id "
            "WHERE own.user_id = :s AND own.state = 'active' AND other.state = 'active' "
            "AND other.user_id <> :s ORDER BY other.user_id"
        ),
        {"s": sub},
    )
    return [row[0] for row in rows]


async def blocked_between(session: AsyncSession, first: str, second: str) -> bool:
    value = await session.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM app.chat_blocks WHERE (blocker_id = :a AND "
            "blocked_id = :b) OR (blocker_id = :b AND blocked_id = :a))"
        ),
        {"a": first, "b": second},
    )
    return bool(value)


async def blockers_of(session: AsyncSession, sender: str, user_ids: list[str]) -> set[str]:
    """Funkcja zwraca członków z listy, którzy zablokowali nadawcę."""
    if not user_ids:
        return set()
    rows = await session.execute(
        text(
            "SELECT blocker_id FROM app.chat_blocks WHERE blocked_id = :s "
            "AND blocker_id = ANY(:ids)"
        ),
        {"s": sender, "ids": user_ids},
    )
    return {row[0] for row in rows}


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
