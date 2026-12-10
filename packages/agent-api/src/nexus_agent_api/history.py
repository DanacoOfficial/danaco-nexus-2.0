# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/history.py
# Responsibility:   Implements history.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Historia wiadomości rozmowy stronami od najnowszej (`GET /conversations/{id}/messages`)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from nexus_agent.db import Message
from sqlalchemy import select

from nexus_agent_api.access import current_owner, require_access
from nexus_agent_api.conversation_support import database_of, owned_conversation

router = APIRouter(
    prefix="/conversations",
    tags=["conversations"],
    dependencies=[Depends(require_access)],
)

#: Historia pokazuje wypowiedzi; wyniki narzędzi (`tool_results`) są częścią przebiegu.
VISIBLE_KINDS = ("user", "assistant")
DEFAULT_LIMIT = 50
MAX_LIMIT = 200


def _text_of(message: Message) -> str:
    """Funkcja zwraca tekst wypowiedzi; dla użytkownika tekst wpisany, bez wykazu załączników."""
    meta = message.meta or {}
    if message.kind == "user" and isinstance(meta.get("text"), str):
        return str(meta["text"])
    blocks = message.content or []
    return "".join(str(block.get("text", "")) for block in blocks if block.get("type") == "text")


def _item(message: Message) -> dict[str, Any]:
    meta = message.meta or {}
    return {
        "id": message.id,
        "role": message.role,
        "run_id": str(message.run_id) if message.run_id else None,
        "text": _text_of(message),
        "file_refs": list(meta.get("file_ids", [])),
        "created_at": message.created_at.isoformat(),
    }


@router.get("/{conversation_id}/messages")
async def list_messages(
    conversation_id: uuid.UUID,
    request: Request,
    before_id: int | None = Query(None, ge=1),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    owner: uuid.UUID = Depends(current_owner),
) -> dict[str, Any]:
    """Funkcja zwraca stronę historii w kolejności chronologicznej i kursor starszej strony."""
    database = database_of(request)
    await owned_conversation(database, conversation_id, owner)
    query = select(Message).where(
        Message.conversation_id == conversation_id, Message.kind.in_(VISIBLE_KINDS)
    )
    if before_id is not None:
        query = query.where(Message.id < before_id)
    async with database.session() as session:
        rows = (await session.scalars(query.order_by(Message.id.desc()).limit(limit + 1))).all()
    page = list(rows[:limit])
    older = page[-1].id if len(rows) > limit else None
    return {"items": [_item(message) for message in reversed(page)], "next_before_id": older}


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
