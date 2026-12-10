# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/service/moderation.py
# Responsibility:   Implements moderation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Reguły blokad, zgłoszeń nadużyć i rozstrzygnięć operatora.

Zgłoszenie zapisuje kopię zgłoszonych wiadomości (`evidence`) i zdarzenie `chat.report.created`
bez treści. Rozstrzygnięcie `remove_content` usuwa zgłoszone wiadomości u wszystkich, a `mute`
i `suspend` zakładają sankcję na konto zgłoszonej osoby.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final

from nexus_api_contracts.events import uuid7
from nexus_api_contracts.problems import ProblemError
from nexus_events.outbox import Outbox
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_chat.repository import messages as message_store
from nexus_chat.repository import moderation as store
from nexus_chat.repository.messages import Message
from nexus_chat.repository.moderation import Report
from nexus_chat.service import events
from nexus_chat.service.conversations import Actor, require_member

__all__ = [
    "MAX_REPORTED_MESSAGES",
    "Decision",
    "Report",
    "ReportDraft",
    "get_report",
    "list_reports",
    "report",
    "require_not_sanctioned",
    "resolve",
    "sanction",
]

#: Zgłoszenie wskazuje najwyżej tyle wiadomości.
MAX_REPORTED_MESSAGES: Final = 20
DECISION_STATES: Final = {
    "dismiss": "dismissed",
    "remove_content": "actioned",
    "mute": "actioned",
    "suspend": "actioned",
}


@dataclass(frozen=True)
class ReportDraft:
    """Klasa opisuje zgłoszenie przesłane przez użytkownika."""

    conversation_id: str
    message_ids: list[str]
    reason: str
    comment: str | None
    reported_user_id: str | None


@dataclass(frozen=True)
class Decision:
    """Klasa opisuje rozstrzygnięcie operatora."""

    decision: str
    reason: str
    until: datetime | None
    operator: str


async def get_report(session: AsyncSession, report_id: str) -> Report:
    found = await store.report(session, report_id)
    if found is None:
        raise ProblemError("not-found", "Nie ma takiego zgłoszenia.")
    return found


async def list_reports(
    session: AsyncSession, state: str | None, after: tuple[datetime, str] | None, limit: int
) -> list[Report]:
    return await store.reports(session, state, after, limit)


def _evidence(found: list[Message]) -> list[dict[str, object]]:
    return [
        {
            "id": message.id,
            "seq": message.seq,
            "sender_id": message.sender_id,
            "body": message.body,
            "created_at": message.created_at.isoformat(),
            "edited_at": message.edited_at.isoformat() if message.edited_at else None,
        }
        for message in found
    ]


async def _reported_messages(
    session: AsyncSession, actor: Actor, draft: ReportDraft, first_visible_seq: int
) -> list[Message]:
    found: list[Message] = []
    for message_id in dict.fromkeys(draft.message_ids):
        message = await message_store.get(session, message_id)
        if (
            message is None
            or message.conversation_id != draft.conversation_id
            or message.seq < first_visible_seq
        ):
            raise ProblemError(
                "validation-failed",
                "Zgłoszenie wskazuje wiadomość spoza rozmowy.",
                errors=[{"pointer": "/message_ids", "detail": message_id}],
            )
        found.append(message)
    return found


def _reported_user(actor: Actor, draft: ReportDraft, found: list[Message]) -> str:
    senders = {message.sender_id for message in found if message.sender_id != actor.sub}
    if draft.reported_user_id is not None:
        senders.add(draft.reported_user_id)
    if len(senders) != 1 or actor.sub in senders:
        raise ProblemError(
            "validation-failed",
            "Zgłoszenie musi dotyczyć jednej innej osoby.",
            errors=[{"pointer": "/reported_user_id", "detail": "wskaż jedną osobę"}],
        )
    return senders.pop()


async def report(session: AsyncSession, outbox: Outbox, actor: Actor, draft: ReportDraft) -> Report:
    """Funkcja zapisuje zgłoszenie członka rozmowy z kopią zgłoszonych wiadomości."""
    _, member = await require_member(
        session, draft.conversation_id, actor.sub, states=("active", "request")
    )
    found = await _reported_messages(session, actor, draft, member.first_visible_seq)
    created = Report(
        id=uuid7(),
        reporter_id=actor.sub,
        reported_user_id=_reported_user(actor, draft, found),
        conversation_id=draft.conversation_id,
        message_ids=[message.id for message in found],
        reason=draft.reason,
        comment=draft.comment,
        evidence=_evidence(found),
        state="open",
        created_at=datetime.now(UTC),
        resolved_by=None,
        resolved_at=None,
        resolution=None,
        resolution_reason=None,
    )
    await store.insert_report(session, created)
    await events.publish(
        session,
        outbox,
        "chat.report.created",
        actor.sub,
        {"object_id": created.id, "reason": created.reason},
        actor.request_id,
    )
    return created


async def resolve(session: AsyncSession, report_id: str, decision: Decision) -> Report:
    """Funkcja wykonuje rozstrzygnięcie otwartego zgłoszenia i zwraca zgłoszenie sprzed zmiany."""
    found = await store.report(session, report_id, lock=True)
    if found is None:
        raise ProblemError("not-found", "Nie ma takiego zgłoszenia.")
    if found.state != "open":
        raise ProblemError("conflict", "Zgłoszenie jest już rozstrzygnięte.", conflict="state")
    if decision.decision == "remove_content":
        for message_id in found.message_ids:
            await message_store.tombstone(session, message_id)
    if decision.decision in ("mute", "suspend"):
        await store.add_sanction(
            session,
            uuid7(),
            found.reported_user_id,
            decision.decision,
            decision.until,
            decision.reason,
            found.id,
            decision.operator,
        )
    await store.resolve_report(
        session,
        found.id,
        DECISION_STATES[decision.decision],
        decision.decision,
        decision.reason,
        decision.operator,
    )
    return found


async def sanction(session: AsyncSession, sub: str) -> str | None:
    """Funkcja zwraca trwającą sankcję konta (`suspend` przed `mute`) albo `None`."""
    return await store.active_sanction(session, sub)


async def require_not_sanctioned(session: AsyncSession, sub: str) -> None:
    """Funkcja odrzuca wysyłkę konta z trwającą sankcją `mute` albo `suspend`."""
    if await store.active_sanction(session, sub) is not None:
        raise ProblemError(
            "conflict",
            "Konto ma ograniczone wysyłanie wiadomości po rozstrzygnięciu zgłoszenia.",
            conflict="state",
        )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
