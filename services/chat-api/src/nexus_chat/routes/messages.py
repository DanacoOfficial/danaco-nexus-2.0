# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/routes/messages.py
# Responsibility:   Implements messages.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy wiadomości i kursora odczytu (`/api/chat/v1/conversations/{id}/messages`,
`/api/chat/v1/messages/{id}`, `/api/chat/v1/conversations/{id}/read`)."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, Field

from nexus_chat.auth import Reader, Writer
from nexus_chat.broker import fanout
from nexus_chat.request_context import current_request_id
from nexus_chat.runtime import Runtime
from nexus_chat.service import messages as service
from nexus_chat.service.conversations import Actor
from nexus_chat.service.messages import Message

router = APIRouter()


class SendMessage(BaseModel):
    client_msg_id: uuid.UUID
    body: str = Field(min_length=1, max_length=service.MAX_BODY)
    reply_to_id: uuid.UUID | None = None
    mentions: list[str] = Field(default_factory=list, max_length=50)


class EditMessage(BaseModel):
    body: str = Field(min_length=1, max_length=service.MAX_BODY)


class ReadCursor(BaseModel):
    seq: int = Field(ge=0)


class ReadState(BaseModel):
    last_read_seq: int


class MessageItem(BaseModel):
    """Model opisuje wiadomość; usunięta wiadomość ma pustą treść i `deleted_at`."""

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


class MessagePage(BaseModel):
    items: list[MessageItem]


def _item(message: Message) -> MessageItem:
    return MessageItem(**message.__dict__)


def _runtime(request: Request) -> Runtime:
    runtime: Runtime = request.app.state.runtime
    return runtime


def _actor(sub: str) -> Actor:
    return Actor(sub=sub, request_id=current_request_id())


@router.get("/conversations/{conversation_id}/messages")
async def list_messages(
    request: Request,
    caller: Reader,
    conversation_id: str,
    before_seq: Annotated[int | None, Query(ge=1)] = None,
    after_seq: Annotated[int | None, Query(ge=0)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> MessagePage:
    async with _runtime(request).sessions() as session:
        found = await service.history(
            session, _actor(caller.sub), conversation_id, before_seq, after_seq, limit
        )
    return MessagePage(items=[_item(message) for message in found])


@router.post("/conversations/{conversation_id}/messages", status_code=201)
async def send_message(
    request: Request, response: Response, caller: Writer, conversation_id: str, body: SendMessage
) -> MessageItem:
    runtime = _runtime(request)
    draft = service.Draft(
        client_msg_id=str(body.client_msg_id),
        body=body.body,
        reply_to_id=str(body.reply_to_id) if body.reply_to_id else None,
        mentions=body.mentions,
    )
    async with runtime.sessions() as session, session.begin():
        message, created = await service.send(
            session, runtime.outbox, _actor(caller.sub), conversation_id, draft
        )
    if created:
        await fanout.conversation_event(
            runtime, conversation_id, "message.sent", message.seq, fanout.message_payload(message)
        )
    else:
        response.status_code = 200
    return _item(message)


@router.patch("/messages/{message_id}")
async def edit_message(
    request: Request, caller: Writer, message_id: str, body: EditMessage
) -> MessageItem:
    runtime = _runtime(request)
    async with runtime.sessions() as session, session.begin():
        message = await service.edit(
            session,
            runtime.outbox,
            _actor(caller.sub),
            message_id,
            body.body,
            runtime.settings.edit_window_seconds,
        )
    await fanout.conversation_event(
        runtime,
        message.conversation_id,
        "message.edited",
        message.seq,
        fanout.message_payload(message),
    )
    return _item(message)


@router.delete("/messages/{message_id}", status_code=204)
async def delete_message(
    request: Request, caller: Writer, message_id: str, scope: Literal["me", "all"] = "me"
) -> Response:
    runtime = _runtime(request)
    async with runtime.sessions() as session, session.begin():
        message = await service.delete(
            session, runtime.outbox, _actor(caller.sub), message_id, scope
        )
    await fanout.conversation_event(
        runtime,
        message.conversation_id,
        "message.deleted",
        message.seq,
        {"message_id": message.id, "scope": scope},
        recipients=[caller.sub] if scope == "me" else None,
    )
    return Response(status_code=204)


@router.post("/conversations/{conversation_id}/read")
async def mark_read(
    request: Request, caller: Writer, conversation_id: str, body: ReadCursor
) -> ReadState:
    runtime = _runtime(request)
    announce = await fanout.should_announce_read(runtime, caller.sub, conversation_id)
    async with runtime.sessions() as session, session.begin():
        cursor = await service.mark_read(
            session, runtime.outbox, _actor(caller.sub), conversation_id, body.seq, announce
        )
    await fanout.receipt(runtime, conversation_id, caller.sub, cursor)
    return ReadState(last_read_seq=cursor)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
