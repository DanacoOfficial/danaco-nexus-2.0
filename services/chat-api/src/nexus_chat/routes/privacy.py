# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/routes/privacy.py
# Responsibility:   Implements privacy.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy prywatności i bezpieczeństwa: blokady (`/blocks`), zgłoszenia nadużyć (`/reports`)
i ustawienia (`/settings`)."""

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from nexus_chat.auth import Writer
from nexus_chat.request_context import current_request_id
from nexus_chat.runtime import Runtime
from nexus_chat.service import moderation, privacy
from nexus_chat.service.conversations import Actor

router = APIRouter()


class BlockRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=256)


class BlockItem(BaseModel):
    user_id: str
    created_at: datetime


class BlockPage(BaseModel):
    items: list[BlockItem]


class ReportRequest(BaseModel):
    conversation_id: uuid.UUID
    message_ids: list[uuid.UUID] = Field(
        default_factory=list, max_length=moderation.MAX_REPORTED_MESSAGES
    )
    reported_user_id: str | None = Field(default=None, min_length=1, max_length=256)
    reason: Literal["spam", "harassment", "illegal", "other"]
    comment: str | None = Field(default=None, max_length=1000)


class ReportCreated(BaseModel):
    id: str
    state: str
    created_at: datetime


class ChatSettings(BaseModel):
    read_receipts: bool = True
    presence_visible: bool = True
    last_seen_visible: bool = True
    who_can_message: Literal["contacts_and_requests", "contacts_only"] = "contacts_and_requests"


def _runtime(request: Request) -> Runtime:
    runtime: Runtime = request.app.state.runtime
    return runtime


def _actor(sub: str) -> Actor:
    return Actor(sub=sub, request_id=current_request_id())


@router.get("/blocks")
async def list_blocks(request: Request, caller: Writer) -> BlockPage:
    async with _runtime(request).sessions() as session:
        found = await privacy.blocks(session, _actor(caller.sub))
    return BlockPage(
        items=[BlockItem(user_id=item.blocked_id, created_at=item.created_at) for item in found]
    )


@router.post("/blocks", status_code=201, responses={204: {"description": "Blokada już istniała."}})
async def add_block(request: Request, caller: Writer, body: BlockRequest) -> Response:
    async with _runtime(request).sessions() as session, session.begin():
        created = await privacy.block(session, _actor(caller.sub), body.user_id)
    return Response(status_code=201 if created else 204)


@router.delete("/blocks/{user_id}", status_code=204)
async def remove_block(request: Request, caller: Writer, user_id: str) -> Response:
    async with _runtime(request).sessions() as session, session.begin():
        await privacy.unblock(session, _actor(caller.sub), user_id)
    return Response(status_code=204)


@router.post("/reports", status_code=201)
async def create_report(request: Request, caller: Writer, body: ReportRequest) -> ReportCreated:
    runtime = _runtime(request)
    draft = moderation.ReportDraft(
        conversation_id=str(body.conversation_id),
        message_ids=[str(item) for item in body.message_ids],
        reason=body.reason,
        comment=body.comment,
        reported_user_id=body.reported_user_id,
    )
    async with runtime.sessions() as session, session.begin():
        created = await moderation.report(session, runtime.outbox, _actor(caller.sub), draft)
    return ReportCreated(id=created.id, state=created.state, created_at=created.created_at)


@router.get("/settings")
async def get_settings(request: Request, caller: Writer) -> ChatSettings:
    async with _runtime(request).sessions() as session:
        found = await privacy.settings(session, _actor(caller.sub))
    return ChatSettings(**found.__dict__)


@router.put("/settings")
async def put_settings(request: Request, caller: Writer, body: ChatSettings) -> ChatSettings:
    async with _runtime(request).sessions() as session, session.begin():
        await privacy.save_settings(
            session, _actor(caller.sub), privacy.Privacy(**body.model_dump())
        )
    return body


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
