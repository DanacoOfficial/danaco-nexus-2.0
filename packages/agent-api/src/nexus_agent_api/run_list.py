# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/run_list.py
# Responsibility:   Implements run_list.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Lista przebiegów konta od najnowszego z kursorem i filtrami (`GET /runs`)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from nexus_agent.db import Conversation, Run
from sqlalchemy import Select, and_, or_, select

from nexus_agent_api.access import current_owner, require_access
from nexus_agent_api.conversation_support import database_of
from nexus_agent_api.run_view import run_state

router = APIRouter(prefix="/runs", tags=["runs"], dependencies=[Depends(require_access)])

DEFAULT_LIMIT = 50
MAX_LIMIT = 200
RUN_STATUSES = ("queued", "running", "done", "failed", "cancelled")
STATUS_PATTERN = "^(" + "|".join(RUN_STATUSES) + ")$"


def encode_cursor(run: Run) -> str:
    """Funkcja zwraca kursor następnej strony: czas przyjęcia i identyfikator przebiegu."""
    return f"{run.created_at.isoformat()}_{run.id}"


def decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    """Funkcja odczytuje kursor; kursor w złym formacie daje 422."""
    created, _, run_id = cursor.rpartition("_")
    try:
        return datetime.fromisoformat(created), uuid.UUID(run_id)
    except ValueError as error:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Nieprawidłowy kursor."
        ) from error


def _filtered(
    query: Select[tuple[Run, Conversation]],
    conversation_id: uuid.UUID | None,
    run_status: str | None,
    since: datetime | None,
    until: datetime | None,
) -> Select[tuple[Run, Conversation]]:
    if conversation_id is not None:
        query = query.where(Run.conversation_id == conversation_id)
    if run_status is not None:
        query = query.where(Run.status == run_status)
    if since is not None:
        query = query.where(Run.created_at >= since)
    if until is not None:
        query = query.where(Run.created_at < until)
    return query


def _item(run: Run, conversation: Conversation) -> dict[str, Any]:
    meta = conversation.meta or {}
    return {
        **run_state(run),
        "conversation_title": conversation.title,
        "source_app": meta.get("source_app", "agent"),
    }


@router.get("")
async def list_runs(
    request: Request,
    cursor: str | None = Query(None, max_length=120),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    conversation_id: uuid.UUID | None = None,
    run_status: str | None = Query(None, alias="status", pattern=STATUS_PATTERN),
    since: Annotated[datetime | None, Query(alias="from")] = None,
    until: Annotated[datetime | None, Query(alias="to")] = None,
    owner: uuid.UUID = Depends(current_owner),
) -> dict[str, Any]:
    """Funkcja zwraca stronę przebiegów konta od najnowszego; rozmowy incognito są pominięte."""
    query = (
        select(Run, Conversation)
        .join(Conversation, Conversation.id == Run.conversation_id)
        .where(Conversation.owner_id == owner, Conversation.incognito.is_(False))
    )
    query = _filtered(query, conversation_id, run_status, since, until)
    if cursor:
        created, run_id = decode_cursor(cursor)
        query = query.where(
            or_(Run.created_at < created, and_(Run.created_at == created, Run.id < run_id))
        )
    query = query.order_by(Run.created_at.desc(), Run.id.desc()).limit(limit + 1)
    async with database_of(request).session() as session:
        rows = (await session.execute(query)).all()
    page = rows[:limit]
    following = encode_cursor(page[-1][0]) if len(rows) > limit else None
    items = [_item(run, conversation) for run, conversation in page]
    return {"items": items, "next_cursor": following}


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
