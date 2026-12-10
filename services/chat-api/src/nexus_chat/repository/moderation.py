# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/repository/moderation.py
# Responsibility:   Implements moderation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapytania SQL blokad, zgłoszeń nadużyć i sankcji (schemat `app`)."""

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class Block:
    blocked_id: str
    created_at: datetime


@dataclass(frozen=True)
class Report:
    """Klasa opisuje wiersz `chat_reports`."""

    id: str
    reporter_id: str | None
    reported_user_id: str
    conversation_id: str
    message_ids: list[str]
    reason: str
    comment: str | None
    evidence: list[dict[str, Any]]
    state: str
    created_at: datetime
    resolved_by: str | None
    resolved_at: datetime | None
    resolution: str | None
    resolution_reason: str | None


_REPORT_COLUMNS = (
    "id::text, reporter_id, reported_user_id, conversation_id::text, "
    "ARRAY(SELECT m::text FROM unnest(message_ids) AS m), reason, comment, evidence, state, "
    "created_at, resolved_by, resolved_at, resolution, resolution_reason"
)


def _report(row: Any) -> Report:
    return Report(*row)


async def blocks(session: AsyncSession, blocker: str) -> list[Block]:
    rows = await session.execute(
        text(
            "SELECT blocked_id, created_at FROM app.chat_blocks WHERE blocker_id = :b "
            "ORDER BY created_at DESC, blocked_id"
        ),
        {"b": blocker},
    )
    return [Block(*row) for row in rows]


async def add_block(session: AsyncSession, blocker: str, blocked: str) -> bool:
    """Funkcja zapisuje blokadę i zwraca `True`, gdy wcześniej jej nie było."""
    result = await session.execute(
        text(
            "INSERT INTO app.chat_blocks (blocker_id, blocked_id) VALUES (:b, :d) "
            "ON CONFLICT DO NOTHING"
        ),
        {"b": blocker, "d": blocked},
    )
    return bool(getattr(result, "rowcount", 0))


async def remove_block(session: AsyncSession, blocker: str, blocked: str) -> None:
    await session.execute(
        text("DELETE FROM app.chat_blocks WHERE blocker_id = :b AND blocked_id = :d"),
        {"b": blocker, "d": blocked},
    )


async def insert_report(session: AsyncSession, report: Report) -> None:
    await session.execute(
        text(
            "INSERT INTO app.chat_reports (id, reporter_id, reported_user_id, conversation_id, "
            "message_ids, reason, comment, evidence, state, created_at) VALUES (:id, :reporter, "
            ":reported, :c, CAST(:messages AS uuid[]), :reason, :comment, CAST(:evidence AS jsonb), "
            ":state, :created)"
        ),
        {
            "id": report.id,
            "reporter": report.reporter_id,
            "reported": report.reported_user_id,
            "c": report.conversation_id,
            "messages": report.message_ids,
            "reason": report.reason,
            "comment": report.comment,
            "evidence": json.dumps(report.evidence, ensure_ascii=False, default=str),
            "state": report.state,
            "created": report.created_at,
        },
    )


async def report(session: AsyncSession, report_id: str, *, lock: bool = False) -> Report | None:
    suffix = " FOR UPDATE" if lock else ""
    row = (
        await session.execute(
            text(f"SELECT {_REPORT_COLUMNS} FROM app.chat_reports WHERE id = :id{suffix}"),
            {"id": report_id},
        )
    ).first()
    return None if row is None else _report(row)


async def reports(
    session: AsyncSession, state: str | None, after: tuple[datetime, str] | None, limit: int
) -> list[Report]:
    """Funkcja zwraca zgłoszenia od najstarszego; `after` to para (czas, identyfikator) kursora."""
    clauses = ["(CAST(:state AS text) IS NULL OR state = :state)"]
    params: dict[str, Any] = {"state": state, "limit": limit}
    if after is not None:
        clauses.append("(created_at, id) > (:at, CAST(:after_id AS uuid))")
        params.update(at=after[0], after_id=after[1])
    rows = await session.execute(
        text(
            f"SELECT {_REPORT_COLUMNS} FROM app.chat_reports WHERE {' AND '.join(clauses)} "
            "ORDER BY created_at, id LIMIT :limit"
        ),
        params,
    )
    return [_report(row) for row in rows]


async def resolve_report(
    session: AsyncSession,
    report_id: str,
    state: str,
    resolution: str,
    reason: str,
    resolved_by: str,
) -> None:
    await session.execute(
        text(
            "UPDATE app.chat_reports SET state = :state, resolution = :resolution, "
            "resolution_reason = :reason, resolved_by = :by, resolved_at = now() WHERE id = :id"
        ),
        {
            "id": report_id,
            "state": state,
            "resolution": resolution,
            "reason": reason,
            "by": resolved_by,
        },
    )


async def add_sanction(
    session: AsyncSession,
    sanction_id: str,
    user_id: str,
    kind: str,
    until: datetime | None,
    reason: str,
    report_id: str | None,
    created_by: str,
) -> None:
    await session.execute(
        text(
            "INSERT INTO app.chat_sanctions (id, user_id, kind, until, reason, report_id, "
            "created_by) VALUES (:id, :u, :kind, :until, :reason, :report, :by)"
        ),
        {
            "id": sanction_id,
            "u": user_id,
            "kind": kind,
            "until": until,
            "reason": reason,
            "report": report_id,
            "by": created_by,
        },
    )


async def active_sanction(session: AsyncSession, user_id: str) -> str | None:
    """Funkcja zwraca najsurowszą trwającą sankcję konta (`suspend` przed `mute`) albo `None`."""
    value = await session.scalar(
        text(
            "SELECT kind FROM app.chat_sanctions WHERE user_id = :u "
            "AND (until IS NULL OR until > now()) "
            "ORDER BY CASE kind WHEN 'suspend' THEN 0 ELSE 1 END LIMIT 1"
        ),
        {"u": user_id},
    )
    return None if value is None else str(value)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
