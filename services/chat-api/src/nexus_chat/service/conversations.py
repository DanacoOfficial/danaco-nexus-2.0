# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/service/conversations.py
# Responsibility:   Implements conversations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Reguły rozmów i członkostwa: rozmowy bezpośrednie i grupowe, prośby o rozmowę, role, wyjście.

Rozmowa bezpośrednia z kontem, z którym nie ma jeszcze rozmowy, jest prośbą: adresat ma stan
`request` do czasu przyjęcia. Grupa ma najwyżej `GROUP_MEMBERS_LIMIT` członków (limit Free
`chat.group_members`; wartość z API uprawnień zastąpi stałą po wdrożeniu trasy uprawnień billing).
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final

from nexus_api_contracts.events import uuid7
from nexus_api_contracts.problems import ProblemError
from nexus_events.outbox import Outbox
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_chat.repository import conversations as store
from nexus_chat.repository import user_settings
from nexus_chat.repository.conversations import Conversation, Member
from nexus_chat.service import events

#: Grupa ma najwyżej tylu członków razem z właścicielem (limit Free `chat.group_members`).
GROUP_MEMBERS_LIMIT: Final = 50

#: Role, które mogą zmieniać skład i tytuł grupy.
MANAGERS: Final = ("owner", "admin")


@dataclass(frozen=True)
class Actor:
    """Klasa opisuje wywołującego: konto z tokenu i identyfikator żądania do kopert zdarzeń."""

    sub: str
    request_id: str | None


def not_found() -> ProblemError:
    return ProblemError("not-found", "Nie ma takiej rozmowy.")


def role_denied(action: str) -> ProblemError:
    return ProblemError(
        "conflict", f"Tylko właściciel albo administrator grupy może {action}.", conflict="state"
    )


def direct_key(first: str, second: str) -> str:
    """Funkcja zwraca klucz rozmowy bezpośredniej: posortowaną parę kont złączoną dwukropkiem."""
    return ":".join(sorted((first, second)))


async def require_member(
    session: AsyncSession, conversation_id: str, sub: str, *, states: tuple[str, ...] = ("active",)
) -> tuple[Conversation, Member]:
    """Funkcja zwraca rozmowę i członkostwo albo zgłasza 404, gdy konto nie jest członkiem."""
    conversation = await store.get(session, conversation_id)
    found = await store.member(session, conversation_id, sub) if conversation else None
    if conversation is None or found is None or found.state not in states:
        raise not_found()
    return conversation, found


async def create_direct(
    session: AsyncSession, outbox: Outbox, actor: Actor, other: str
) -> tuple[Conversation, bool]:
    """Funkcja zwraca istniejącą rozmowę bezpośrednią albo tworzy nową z prośbą do adresata."""
    if other == actor.sub:
        raise ProblemError(
            "validation-failed",
            "Nie można rozpocząć rozmowy z samym sobą.",
            errors=[{"pointer": "/member_ids", "detail": "podaj inne konto"}],
        )
    if await store.blocked_between(session, actor.sub, other):
        raise ProblemError("conflict", "Rozmowa z tym kontem jest zablokowana.", conflict="state")
    key = direct_key(actor.sub, other)
    existing = await store.by_direct_key(session, key)
    if existing is not None:
        await store.update_membership(session, existing.id, actor.sub, {"hidden_at": None})
        return existing, False
    if (await user_settings.privacy(session, other)).who_can_message == "contacts_only":
        raise ProblemError(
            "conflict", "To konto przyjmuje wiadomości tylko od kontaktów.", conflict="state"
        )
    conversation_id = uuid7()
    await store.insert(session, conversation_id, "direct", None, actor.sub, key)
    await store.add_member(session, conversation_id, actor.sub, "member", "active", 1)
    await store.add_member(session, conversation_id, other, "member", "request", 1)
    await _announce_created(session, outbox, actor, conversation_id, "direct", [actor.sub, other])
    await events.publish(
        session,
        outbox,
        "chat.request.created",
        other,
        {"object_id": conversation_id, "from_user_id": actor.sub},
        actor.request_id,
    )
    created = await store.get(session, conversation_id)
    assert created is not None
    return created, True


async def create_group(
    session: AsyncSession, outbox: Outbox, actor: Actor, title: str, member_ids: list[str]
) -> Conversation:
    """Funkcja tworzy grupę: wywołujący jest właścicielem, pozostali członkami."""
    others = [sub for sub in dict.fromkeys(member_ids) if sub != actor.sub]
    if len(others) + 1 > GROUP_MEMBERS_LIMIT:
        raise ProblemError(
            "plan-limit-exceeded",
            f"Grupa może mieć najwyżej {GROUP_MEMBERS_LIMIT} członków.",
            limit_name="chat.group_members",
            limit=GROUP_MEMBERS_LIMIT,
        )
    conversation_id = uuid7()
    await store.insert(session, conversation_id, "group", title, actor.sub, None)
    await store.add_member(session, conversation_id, actor.sub, "owner", "active", 1)
    for sub in others:
        await store.add_member(session, conversation_id, sub, "member", "active", 1)
    await _announce_created(session, outbox, actor, conversation_id, "group", [actor.sub, *others])
    for sub in others:
        await _announce_added(session, outbox, actor, conversation_id, sub, "member")
    created = await store.get(session, conversation_id)
    assert created is not None
    return created


async def _announce_created(
    session: AsyncSession,
    outbox: Outbox,
    actor: Actor,
    conversation_id: str,
    kind: str,
    member_ids: list[str],
) -> None:
    await events.publish(
        session,
        outbox,
        "chat.conversation.created",
        actor.sub,
        {"object_id": conversation_id, "kind": kind, "member_ids": member_ids},
        actor.request_id,
    )


async def _announce_added(
    session: AsyncSession, outbox: Outbox, actor: Actor, conversation_id: str, sub: str, role: str
) -> None:
    await events.publish(
        session,
        outbox,
        "chat.member.added",
        sub,
        {"object_id": conversation_id, "added_by": actor.sub, "role": role},
        actor.request_id,
    )


async def add_members(
    session: AsyncSession, outbox: Outbox, actor: Actor, conversation_id: str, member_ids: list[str]
) -> list[str]:
    """Funkcja dodaje członków grupy z kontrolą roli i limitu; zwraca konta faktycznie dodane."""
    conversation, me = await require_member(session, conversation_id, actor.sub)
    if conversation.kind != "group" or conversation.closed_at is not None:
        raise ProblemError("conflict", "Do tej rozmowy nie można dodać członków.", conflict="state")
    if me.role not in MANAGERS:
        raise role_denied("dodawać członków")
    current = {member.user_id for member in await store.members(session, conversation_id)}
    added = [sub for sub in dict.fromkeys(member_ids) if sub not in current]
    if len(current) + len(added) > GROUP_MEMBERS_LIMIT:
        raise ProblemError(
            "plan-limit-exceeded",
            f"Grupa może mieć najwyżej {GROUP_MEMBERS_LIMIT} członków.",
            limit_name="chat.group_members",
            limit=GROUP_MEMBERS_LIMIT,
        )
    for sub in added:
        await store.add_member(
            session, conversation_id, sub, "member", "active", conversation.last_seq + 1
        )
        await _announce_added(session, outbox, actor, conversation_id, sub, "member")
    return added


async def remove_member(
    session: AsyncSession, outbox: Outbox, actor: Actor, conversation_id: str, user_id: str
) -> None:
    """Funkcja usuwa członka grupy (właściciel, administrator) albo obsługuje wyjście z grupy."""
    conversation, me = await require_member(session, conversation_id, actor.sub)
    if conversation.kind != "group":
        raise ProblemError(
            "conflict", "Z rozmowy bezpośredniej nie można wyjść; można ją ukryć.", conflict="state"
        )
    leaving = user_id == actor.sub
    target = me if leaving else await store.member(session, conversation_id, user_id)
    if target is None or target.state != "active":
        raise ProblemError("not-found", "To konto nie jest członkiem rozmowy.")
    if not leaving and (me.role not in MANAGERS or target.role == "owner"):
        raise role_denied("usuwać członków")
    if leaving and me.role == "owner":
        await _hand_over_ownership(session, conversation_id, actor.sub)
    await store.set_member_state(
        session, conversation_id, user_id, "left" if leaving else "removed"
    )
    await events.publish(
        session,
        outbox,
        "chat.member.removed",
        user_id,
        {"object_id": conversation_id, "reason": "left" if leaving else "removed"},
        actor.request_id,
    )


async def _hand_over_ownership(session: AsyncSession, conversation_id: str, owner: str) -> None:
    """Funkcja przekazuje własność grupy najstarszemu administratorowi albo członkowi."""
    others = [
        m
        for m in await store.members(session, conversation_id)
        if m.user_id != owner and m.state == "active"
    ]
    if not others:
        await store.close(session, conversation_id)
        return
    successor = next((m for m in others if m.role == "admin"), others[0])
    await store.set_role(session, conversation_id, successor.user_id, "owner")


async def change_role(
    session: AsyncSession, actor: Actor, conversation_id: str, user_id: str, role: str
) -> None:
    """Funkcja zmienia rolę członka grupy; przekazanie własności odbiera ją dotychczasowemu
    właścicielowi."""
    conversation, me = await require_member(session, conversation_id, actor.sub)
    target = await store.member(session, conversation_id, user_id)
    if conversation.kind != "group" or target is None or target.state != "active":
        raise ProblemError("not-found", "To konto nie jest członkiem rozmowy.")
    if me.role != "owner" or user_id == actor.sub:
        raise ProblemError(
            "conflict",
            "Tylko właściciel grupy może zmieniać role innych członków.",
            conflict="state",
        )
    await store.set_role(session, conversation_id, user_id, role)
    if role == "owner":
        await store.set_role(session, conversation_id, actor.sub, "admin")


async def decide_request(
    session: AsyncSession, outbox: Outbox, actor: Actor, conversation_id: str, accept: bool
) -> None:
    """Funkcja przyjmuje albo odrzuca prośbę o rozmowę skierowaną do wywołującego."""
    await require_member(session, conversation_id, actor.sub, states=("request",))
    if accept:
        await store.set_member_state(session, conversation_id, actor.sub, "active")
        return
    await store.set_member_state(session, conversation_id, actor.sub, "left")
    await events.publish(
        session,
        outbox,
        "chat.member.removed",
        actor.sub,
        {"object_id": conversation_id, "reason": "left"},
        actor.request_id,
    )


async def hide_or_close(session: AsyncSession, actor: Actor, conversation_id: str) -> bool:
    """Funkcja ukrywa rozmowę u wywołującego; właściciel grupy zamyka grupę dla wszystkich.
    Wynik mówi, czy grupa została zamknięta."""
    conversation, me = await require_member(
        session, conversation_id, actor.sub, states=("active", "request")
    )
    closing = conversation.kind == "group" and me.role == "owner"
    if closing:
        await store.close(session, conversation_id)
    await store.update_membership(
        session, conversation_id, actor.sub, {"hidden_at": datetime.now(UTC)}
    )
    return closing


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
