# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/service/messages.py
# Responsibility:   Implements messages.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Reguły wiadomości: wysyłka z numerem `seq` i idempotencją, historia, edycja, usuwanie, odczyt.

Numer `seq` rezerwuje aktualizacja wiersza rozmowy w transakcji wysyłki, więc wiadomości rozmowy
mają kolejne numery bez luk. Para (`sender_id`, `client_msg_id`) sprawia, że ponowiona wysyłka
zwraca tę samą wiadomość.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final

from nexus_api_contracts.events import uuid7
from nexus_api_contracts.problems import ProblemError
from nexus_events.outbox import Outbox
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_chat.repository import conversations as conversation_store
from nexus_chat.repository import messages as store
from nexus_chat.repository.conversations import Conversation, Member
from nexus_chat.repository.messages import Message
from nexus_chat.service import events
from nexus_chat.service.conversations import Actor, require_member
from nexus_chat.service.moderation import require_not_sanctioned

__all__ = ["MAX_BODY", "Draft", "Message", "delete", "edit", "history", "mark_read", "send"]

#: Wiadomość ma najwyżej tyle znaków.
MAX_BODY: Final = 4000


@dataclass(frozen=True)
class Draft:
    """Klasa opisuje wiadomość do wysłania."""

    client_msg_id: str
    body: str
    reply_to_id: str | None
    mentions: list[str]


def _check_body(body: str) -> str:
    text = body.strip()
    if not text:
        raise ProblemError(
            "validation-failed",
            "Wiadomość nie może być pusta.",
            errors=[{"pointer": "/body", "detail": "podaj treść"}],
        )
    if len(text) > MAX_BODY:
        raise ProblemError(
            "validation-failed",
            f"Wiadomość może mieć najwyżej {MAX_BODY} znaków.",
            errors=[{"pointer": "/body", "detail": f"limit {MAX_BODY}"}],
        )
    return text


def _recipients(members: list[Member], sender: str, blockers: set[str], now: datetime) -> list[str]:
    """Funkcja zwraca odbiorców powiadomienia: aktywnych członków bez nadawcy, wyciszonych,
    poziomu `none` i blokujących nadawcę."""
    return [
        member.user_id
        for member in members
        if member.user_id != sender
        and member.state in ("active", "request")
        and member.notify_level != "none"
        and (member.muted_until is None or member.muted_until <= now)
        and member.user_id not in blockers
    ]


async def send(
    session: AsyncSession, outbox: Outbox, actor: Actor, conversation_id: str, draft: Draft
) -> tuple[Message, bool]:
    """Funkcja zapisuje wiadomość albo zwraca wcześniej zapisaną o tym samym `client_msg_id`;
    druga wartość mówi, czy wiadomość powstała teraz."""
    existing = await store.by_client_id(session, actor.sub, draft.client_msg_id)
    if existing is not None:
        if existing.conversation_id != conversation_id:
            raise ProblemError(
                "idempotency-key-reused", "Ten identyfikator wiadomości użyto już w innej rozmowie."
            )
        return existing, False
    conversation, _ = await require_member(session, conversation_id, actor.sub)
    if conversation.closed_at is not None:
        raise ProblemError("conflict", "Grupa jest zamknięta.", conflict="state")
    await require_not_sanctioned(session, actor.sub)
    body = _check_body(draft.body)
    members = await conversation_store.members(session, conversation_id)
    await _check_direct_peer(session, conversation, members, actor.sub)
    member_ids = {member.user_id for member in members}
    message = Message(
        id=uuid7(),
        conversation_id=conversation_id,
        seq=await conversation_store.next_seq(session, conversation_id),
        sender_id=actor.sub,
        client_msg_id=draft.client_msg_id,
        kind="text",
        body=body,
        reply_to_id=draft.reply_to_id,
        mentions=[sub for sub in dict.fromkeys(draft.mentions) if sub in member_ids],
        created_at=datetime.now(UTC),
        edited_at=None,
        deleted_at=None,
    )
    await store.insert(session, message)
    await conversation_store.unhide_for_recipients(session, conversation_id)
    await _announce(session, outbox, actor, message, members)
    return message, True


async def _check_direct_peer(
    session: AsyncSession, conversation: Conversation, members: list[Member], sender: str
) -> None:
    if conversation.kind != "direct":
        return
    peer = next((m.user_id for m in members if m.user_id != sender), None)
    if peer is not None and await conversation_store.blocked_between(session, sender, peer):
        raise ProblemError("conflict", "Rozmowa z tym kontem jest zablokowana.", conflict="state")


async def _announce(
    session: AsyncSession, outbox: Outbox, actor: Actor, message: Message, members: list[Member]
) -> None:
    now = datetime.now(UTC)
    blockers = await conversation_store.blockers_of(
        session, actor.sub, [m.user_id for m in members if m.user_id != actor.sub]
    )
    recipients = _recipients(members, actor.sub, blockers, now)
    levels = {member.user_id: member.notify_level for member in members}
    data = {
        "object_id": message.id,
        "conversation_id": message.conversation_id,
        "seq": message.seq,
        "kind": "text",
        "has_attachments": False,
        "recipient_ids": recipients,
        "mention_ids": [sub for sub in message.mentions if levels.get(sub, "none") != "none"],
        "is_request": any(m.state == "request" for m in members if m.user_id != actor.sub),
    }
    await events.publish(session, outbox, "chat.message.created", actor.sub, data, actor.request_id)


async def history(
    session: AsyncSession,
    actor: Actor,
    conversation_id: str,
    before_seq: int | None,
    after_seq: int | None,
    limit: int,
) -> list[Message]:
    """Funkcja zwraca historię widoczną dla członka (także adresata prośby o rozmowę)."""
    _, member = await require_member(
        session, conversation_id, actor.sub, states=("active", "request")
    )
    return await store.history(
        session, conversation_id, actor.sub, member.first_visible_seq, before_seq, after_seq, limit
    )


async def _own_message(
    session: AsyncSession, actor: Actor, message_id: str
) -> tuple[Message, Member]:
    message = await store.get(session, message_id, lock=True)
    if message is None:
        raise ProblemError("not-found", "Nie ma takiej wiadomości.")
    _, member = await require_member(
        session, message.conversation_id, actor.sub, states=("active", "request")
    )
    if message.seq < member.first_visible_seq:
        raise ProblemError("not-found", "Nie ma takiej wiadomości.")
    return message, member


async def edit(
    session: AsyncSession,
    outbox: Outbox,
    actor: Actor,
    message_id: str,
    body: str,
    window_seconds: int,
) -> Message:
    """Funkcja zmienia treść własnej wiadomości w oknie czasu `window_seconds` od wysłania."""
    message, _ = await _own_message(session, actor, message_id)
    if message.sender_id != actor.sub or message.deleted_at is not None:
        raise ProblemError(
            "conflict", "Można edytować tylko własne, nieusunięte wiadomości.", conflict="state"
        )
    if datetime.now(UTC) - message.created_at > timedelta(seconds=window_seconds):
        raise ProblemError("conflict", "Minął czas na edycję tej wiadomości.", conflict="state")
    await store.edit(session, message_id, _check_body(body))
    await events.publish(
        session,
        outbox,
        "chat.message.edited",
        actor.sub,
        {"object_id": message_id, "conversation_id": message.conversation_id, "seq": message.seq},
        actor.request_id,
    )
    updated = await store.get(session, message_id)
    assert updated is not None
    return updated


async def delete(
    session: AsyncSession, outbox: Outbox, actor: Actor, message_id: str, scope: str
) -> Message:
    """Funkcja ukrywa wiadomość u wywołującego (`me`) albo usuwa ją u wszystkich (`all`) i zwraca
    wiadomość sprzed zmiany."""
    message, member = await _own_message(session, actor, message_id)
    if scope == "me":
        await store.hide(session, message_id, actor.sub)
        return message
    conversation = await conversation_store.get(session, message.conversation_id)
    may_moderate = (
        conversation is not None
        and conversation.kind == "group"
        and member.role in ("owner", "admin")
    )
    if message.sender_id != actor.sub and not may_moderate:
        raise ProblemError(
            "conflict",
            "U wszystkich może usunąć wiadomość tylko jej nadawca albo administrator grupy.",
            conflict="state",
        )
    if message.deleted_at is not None:
        return message
    await store.tombstone(session, message_id)
    await events.publish(
        session,
        outbox,
        "chat.message.deleted",
        message.sender_id,
        {"object_id": message_id, "conversation_id": message.conversation_id, "scope": "all"},
        actor.request_id,
    )
    return message


async def mark_read(
    session: AsyncSession,
    outbox: Outbox,
    actor: Actor,
    conversation_id: str,
    seq: int,
    announce: bool,
) -> int:
    """Funkcja przesuwa kursor odczytu do `seq` (najwyżej do ostatniej wiadomości) i zwraca kursor;
    `announce` decyduje o zdarzeniu `chat.conversation.read`."""
    conversation, _ = await require_member(
        session, conversation_id, actor.sub, states=("active", "request")
    )
    target = min(seq, conversation.last_seq)
    moved = await conversation_store.advance_read(session, conversation_id, actor.sub, target)
    if moved and announce:
        await events.publish(
            session,
            outbox,
            "chat.conversation.read",
            actor.sub,
            {"object_id": conversation_id, "seq": target},
            actor.request_id,
        )
    return await conversation_store.read_cursor(session, conversation_id, actor.sub)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
