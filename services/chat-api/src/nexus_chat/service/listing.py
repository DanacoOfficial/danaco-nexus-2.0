# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/service/listing.py
# Responsibility:   Implements listing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odczyt rozmów i członków oraz zmiany tytułu i własnych ustawień członkostwa."""

from datetime import UTC, datetime
from typing import Any

from nexus_api_contracts.problems import ProblemError
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_chat.repository import conversations as store
from nexus_chat.repository.conversations import Member
from nexus_chat.service.conversations import MANAGERS, Actor, require_member, role_denied


def _last_message(row: dict[str, Any]) -> dict[str, Any] | None:
    """Funkcja buduje podgląd ostatniej widocznej wiadomości; usunięta wiadomość nie ma treści."""
    if row["last_sender_id"] is None:
        return None
    deleted = row["last_deleted_at"] is not None
    return {
        "sender_id": row["last_sender_id"],
        "kind": row["last_kind"],
        "preview": "" if deleted else row["last_preview"],
        "deleted": deleted,
    }


def _summary(row: dict[str, Any]) -> dict[str, Any]:
    return {
        **row,
        "member_ids": list(row["member_ids"] or []),
        "unread_count": int(row["unread"]),
        "archived": row["archived_at"] is not None,
        "closed": row["closed_at"] is not None,
        "last_message": _last_message(row),
    }


async def conversations(
    session: AsyncSession, sub: str, before: tuple[datetime, str] | None, limit: int
) -> list[dict[str, Any]]:
    """Funkcja zwraca stronę rozmów konta od najnowszej aktywności."""
    return [_summary(row) for row in await store.list_for_user(session, sub, before, limit)]


async def conversation(
    session: AsyncSession, sub: str, conversation_id: str
) -> dict[str, Any] | None:
    """Funkcja zwraca opis jednej rozmowy członka albo `None`."""
    rows = await store.list_for_user(session, sub, None, 1, only_id=conversation_id)
    return _summary(rows[0]) if rows else None


async def members(session: AsyncSession, sub: str, conversation_id: str) -> list[Member]:
    await require_member(session, conversation_id, sub, states=("active", "request"))
    return await store.members(session, conversation_id)


async def rename(session: AsyncSession, actor: Actor, conversation_id: str, title: str) -> None:
    conversation, me = await require_member(session, conversation_id, actor.sub)
    if conversation.kind != "group":
        raise ProblemError("conflict", "Tytuł ma tylko rozmowa grupowa.", conflict="state")
    if me.role not in MANAGERS:
        raise role_denied("zmieniać tytuł")
    await store.update_title(session, conversation_id, title)


async def update_membership(
    session: AsyncSession, actor: Actor, conversation_id: str, changes: dict[str, Any]
) -> None:
    """Funkcja zapisuje wyciszenie, poziom powiadomień i archiwum rozmowy u wywołującego."""
    await require_member(session, conversation_id, actor.sub, states=("active", "request"))
    columns: dict[str, Any] = {}
    if "muted_until" in changes:
        columns["muted_until"] = changes["muted_until"]
    if changes.get("notify_level") is not None:
        columns["notify_level"] = changes["notify_level"]
    if changes.get("archived") is not None:
        columns["archived_at"] = datetime.now(UTC) if changes["archived"] else None
    if columns:
        await store.update_membership(session, conversation_id, actor.sub, columns)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
