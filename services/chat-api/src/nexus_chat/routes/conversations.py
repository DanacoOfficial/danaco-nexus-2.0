# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/routes/conversations.py
# Responsibility:   Implements conversations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy rozmów i członkostwa (`/api/chat/v1/conversations*`)."""

import base64
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request, Response
from nexus_api_contracts.problems import ProblemError
from pydantic import BaseModel, Field

from nexus_chat.auth import Reader, Writer
from nexus_chat.broker import fanout
from nexus_chat.request_context import current_request_id
from nexus_chat.runtime import Runtime
from nexus_chat.service import conversations as service
from nexus_chat.service import listing
from nexus_chat.service.conversations import Actor

router = APIRouter()

Role = Literal["owner", "admin", "member"]


class CreateConversation(BaseModel):
    kind: Literal["direct", "group"]
    title: str | None = Field(default=None, min_length=1, max_length=120)
    member_ids: list[str] = Field(min_length=1, max_length=service.GROUP_MEMBERS_LIMIT)


class LastMessage(BaseModel):
    """Model opisuje podgląd ostatniej widocznej wiadomości rozmowy (do 140 znaków treści)."""

    sender_id: str
    kind: str
    preview: str
    deleted: bool


class ConversationItem(BaseModel):
    """Model opisuje rozmowę na liście i w szczegółach."""

    id: str
    kind: str
    title: str | None
    role: str
    state: str
    member_ids: list[str]
    last_seq: int
    last_read_seq: int
    unread_count: int
    last_message_at: datetime | None
    muted_until: datetime | None
    notify_level: str
    archived: bool
    closed: bool
    last_message: LastMessage | None = None


class ConversationPage(BaseModel):
    items: list[ConversationItem]
    next_cursor: str | None


class MemberItem(BaseModel):
    user_id: str
    role: str
    state: str
    joined_at: datetime


class AddMembers(BaseModel):
    member_ids: list[str] = Field(min_length=1, max_length=service.GROUP_MEMBERS_LIMIT)


class AddedMembers(BaseModel):
    added: list[str]


class RoleChange(BaseModel):
    role: Role


class TitleChange(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class MembershipChange(BaseModel):
    muted_until: datetime | None = None
    notify_level: Literal["all", "mentions", "none"] | None = None
    archived: bool | None = None


def _runtime(request: Request) -> Runtime:
    runtime: Runtime = request.app.state.runtime
    return runtime


def _actor(sub: str) -> Actor:
    return Actor(sub=sub, request_id=current_request_id())


def _encode(at: datetime, conversation_id: str) -> str:
    raw = f"{at.isoformat()}|{conversation_id}".encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _decode(cursor: str | None) -> tuple[datetime, str] | None:
    if not cursor:
        return None
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)).decode()
        at, conversation_id = raw.split("|", 1)
        return datetime.fromisoformat(at), conversation_id
    except ValueError as error:
        raise ProblemError("bad-request", "Niepoprawny kursor strony.") from error


@router.get("/conversations")
async def list_conversations(
    request: Request,
    caller: Reader,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ConversationPage:
    async with _runtime(request).sessions() as session:
        rows = await listing.conversations(session, caller.sub, _decode(cursor), limit + 1)
    items = [ConversationItem(**row) for row in rows[:limit]]
    following = rows[limit - 1] if len(rows) > limit else None
    return ConversationPage(
        items=items,
        next_cursor=_encode(following["sort_at"], following["id"]) if following else None,
    )


@router.post("/conversations", status_code=201)
async def create_conversation(
    request: Request, response: Response, caller: Writer, body: CreateConversation
) -> ConversationItem:
    runtime = _runtime(request)
    actor = _actor(caller.sub)
    async with runtime.sessions() as session, session.begin():
        if body.kind == "direct":
            if len(body.member_ids) != 1:
                raise ProblemError(
                    "validation-failed",
                    "Rozmowa bezpośrednia ma jednego rozmówcę.",
                    errors=[{"pointer": "/member_ids", "detail": "podaj jedno konto"}],
                )
            conversation, created = await service.create_direct(
                session, runtime.outbox, actor, body.member_ids[0]
            )
            if not created:
                response.status_code = 200
        else:
            if body.title is None:
                raise ProblemError(
                    "validation-failed",
                    "Grupa wymaga tytułu.",
                    errors=[{"pointer": "/title", "detail": "podaj tytuł"}],
                )
            conversation = await service.create_group(
                session, runtime.outbox, actor, body.title, body.member_ids
            )
            created = True
    if created:
        await fanout.conversation_changed(runtime, conversation.id, "created")
    return await _detail(runtime, caller.sub, conversation.id)


async def _detail(runtime: Runtime, sub: str, conversation_id: str) -> ConversationItem:
    async with runtime.sessions() as session:
        row = await listing.conversation(session, sub, conversation_id)
    if row is None:
        raise service.not_found()
    return ConversationItem(**row)


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    request: Request, caller: Reader, conversation_id: str
) -> ConversationItem:
    return await _detail(_runtime(request), caller.sub, conversation_id)


@router.patch("/conversations/{conversation_id}")
async def rename_conversation(
    request: Request, caller: Writer, conversation_id: str, body: TitleChange
) -> ConversationItem:
    runtime = _runtime(request)
    async with runtime.sessions() as session, session.begin():
        await listing.rename(session, _actor(caller.sub), conversation_id, body.title)
    await fanout.conversation_changed(runtime, conversation_id, "title")
    return await _detail(runtime, caller.sub, conversation_id)


@router.delete("/conversations/{conversation_id}", status_code=204)
async def hide_conversation(request: Request, caller: Writer, conversation_id: str) -> Response:
    runtime = _runtime(request)
    async with runtime.sessions() as session, session.begin():
        closed = await service.hide_or_close(session, _actor(caller.sub), conversation_id)
    await fanout.conversation_changed(
        runtime,
        conversation_id,
        "closed" if closed else "hidden",
        recipients=None if closed else [caller.sub],
    )
    return Response(status_code=204)


@router.get("/conversations/{conversation_id}/members")
async def list_members(request: Request, caller: Reader, conversation_id: str) -> list[MemberItem]:
    async with _runtime(request).sessions() as session:
        found = await listing.members(session, caller.sub, conversation_id)
    return [
        MemberItem(user_id=m.user_id, role=m.role, state=m.state, joined_at=m.joined_at)
        for m in found
    ]


@router.post("/conversations/{conversation_id}/members", status_code=201)
async def add_members(
    request: Request, caller: Writer, conversation_id: str, body: AddMembers
) -> AddedMembers:
    runtime = _runtime(request)
    async with runtime.sessions() as session, session.begin():
        added = await service.add_members(
            session, runtime.outbox, _actor(caller.sub), conversation_id, body.member_ids
        )
    if added:
        await fanout.conversation_event(
            runtime, conversation_id, "member.added", 0, {"user_ids": added}
        )
    return AddedMembers(added=added)


@router.patch("/conversations/{conversation_id}/members/{user_id}", status_code=204)
async def change_role(
    request: Request, caller: Writer, conversation_id: str, user_id: str, body: RoleChange
) -> Response:
    runtime = _runtime(request)
    async with runtime.sessions() as session, session.begin():
        await service.change_role(session, _actor(caller.sub), conversation_id, user_id, body.role)
    await fanout.conversation_changed(runtime, conversation_id, "roles")
    return Response(status_code=204)


@router.delete("/conversations/{conversation_id}/members/{user_id}", status_code=204)
async def remove_member(
    request: Request, caller: Writer, conversation_id: str, user_id: str
) -> Response:
    runtime = _runtime(request)
    async with runtime.sessions() as session, session.begin():
        await service.remove_member(
            session, runtime.outbox, _actor(caller.sub), conversation_id, user_id
        )
    await fanout.conversation_event(
        runtime, conversation_id, "member.removed", 0, {"user_id": user_id}, also=[user_id]
    )
    return Response(status_code=204)


@router.patch("/conversations/{conversation_id}/membership")
async def change_membership(
    request: Request, caller: Writer, conversation_id: str, body: MembershipChange
) -> ConversationItem:
    runtime = _runtime(request)
    async with runtime.sessions() as session, session.begin():
        await listing.update_membership(
            session, _actor(caller.sub), conversation_id, body.model_dump(exclude_unset=True)
        )
    await fanout.conversation_changed(
        runtime, conversation_id, "membership", recipients=[caller.sub]
    )
    return await _detail(runtime, caller.sub, conversation_id)


@router.post("/conversations/{conversation_id}/request/accept", status_code=204)
async def accept_request(request: Request, caller: Writer, conversation_id: str) -> Response:
    runtime = _runtime(request)
    async with runtime.sessions() as session, session.begin():
        await service.decide_request(
            session, runtime.outbox, _actor(caller.sub), conversation_id, True
        )
    await fanout.conversation_changed(runtime, conversation_id, "request")
    return Response(status_code=204)


@router.post("/conversations/{conversation_id}/request/decline", status_code=204)
async def decline_request(request: Request, caller: Writer, conversation_id: str) -> Response:
    runtime = _runtime(request)
    async with runtime.sessions() as session, session.begin():
        await service.decide_request(
            session, runtime.outbox, _actor(caller.sub), conversation_id, False
        )
    await fanout.conversation_changed(runtime, conversation_id, "request", also=[caller.sub])
    return Response(status_code=204)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
