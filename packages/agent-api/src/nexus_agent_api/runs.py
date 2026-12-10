# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/runs.py
# Responsibility:   Implements runs.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""API zadań agenta: stan, anulowanie, strumień zdarzeń (Server-Sent Events)."""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from nexus_agent.db import Conversation, Database, Message, Run, RunEvent
from nexus_agent.events import EventBus, channel
from nexus_agent.execution import queue as run_queue
from pydantic import BaseModel, Field
from sqlalchemy import select, update

from nexus_agent_api.access import current_owner, require_access
from nexus_agent_api.conversation_support import ACTIVE_STATUSES, DEFAULT_TITLE
from nexus_agent_api.messages import SendMessage, SiteContext, submit_message
from nexus_agent_api.modes import mode_allowed
from nexus_agent_api.run_view import run_state

router = APIRouter(
    prefix="/runs",
    tags=["runs"],
    dependencies=[Depends(require_access)],
)

FINAL_EVENTS = frozenset({"run.completed", "run.failed", "run.cancelled"})
# Z Redisem strumień czeka na powiadomienie; baza jest i tak odczytywana co kilka sekund.
WAIT_SECONDS = 5.0
KEEPALIVE_SECONDS = 15.0


class RunInput(BaseModel):
    """Klasa opisuje wejście przebiegu: tekst, załączniki i tryb głosowy."""

    text: str = Field("", max_length=100_000)
    file_refs: list[uuid.UUID] = Field(default_factory=list, max_length=500)
    voice: bool = False


class StartRun(BaseModel):
    """Klasa opisuje treść `POST /runs` zgodną z kontraktem `docs/architecture/agent-nexus.md`."""

    conversation_id: uuid.UUID | None = None
    incognito: bool = False
    source_app: str = Field("agent", pattern=r"^[a-z][a-z0-9-]{0,39}$")
    mode: str = Field("chat", pattern=r"^[a-z][a-z0-9_]{0,39}$")
    input: RunInput
    context_refs: list[dict[str, Any]] = Field(default_factory=list, max_length=50)
    site_context: SiteContext | None = None


class FollowUp(BaseModel):
    """Klasa opisuje dopisek do znanego przebiegu: tekst i załączniki."""

    text: str = Field("", max_length=100_000)
    file_refs: list[uuid.UUID] = Field(default_factory=list, max_length=500)


def _accepted(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "run_id": result["run_id"],
        "conversation_id": result["conversation_id"],
        "status": result["status"],
        "appended": "dopisek" in result or "dolaczona" in result,
        "replayed": bool(result.get("replayed")),
    }


async def _target_conversation(
    request: Request, payload: StartRun, owner: uuid.UUID, key: str | None
) -> uuid.UUID:
    """Funkcja zwraca rozmowę wysyłki; bez ``conversation_id`` tworzy nową rozmowę konta.

    Powtórzona wysyłka bez rozmowy z tym samym ``Idempotency-Key`` trafia do rozmowy utworzonej
    przy pierwszej wysyłce, więc ponowienie nie tworzy drugiej rozmowy.
    """
    if payload.conversation_id is not None:
        return payload.conversation_id
    database: Database = request.app.state.database
    async with database.session() as session:
        if key:
            earlier = await session.scalar(
                select(Message.conversation_id)
                .join(Conversation, Conversation.id == Message.conversation_id)
                .where(Conversation.owner_id == owner, Message.idempotency_key == key)
                .limit(1)
            )
            if earlier is not None:
                return earlier
        conversation = Conversation(
            owner_id=owner,
            title=DEFAULT_TITLE,
            incognito=payload.incognito,
            meta={"source_app": payload.source_app, "mode": payload.mode},
        )
        session.add(conversation)
    return conversation.id


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def start_run(
    payload: StartRun,
    request: Request,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key", max_length=200),
    owner: uuid.UUID = Depends(current_owner),
) -> dict[str, Any]:
    """Funkcja zleca przebieg w rozmowie albo dołącza wiadomość do trwającego (`appended`)."""
    message = SendMessage(
        text=payload.input.text,
        file_ids=payload.input.file_refs,
        voice=payload.input.voice,
        site_context=payload.site_context,
    )
    if not message.text.strip() and not message.file_ids:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Wiadomość jest pusta.")
    if not mode_allowed(payload.mode, payload.source_app):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Tryb nie jest dostępny dla tej aplikacji."
        )
    extra: dict[str, Any] = {"source_app": payload.source_app, "mode": payload.mode}
    if payload.context_refs:
        extra["context_refs"] = payload.context_refs
    conversation_id = await _target_conversation(request, payload, owner, idempotency_key)
    result = await submit_message(request, conversation_id, message, owner, idempotency_key, extra)
    return _accepted(result)


@router.post("/{run_id}/messages", status_code=status.HTTP_202_ACCEPTED)
async def follow_up_run(
    run_id: uuid.UUID,
    payload: FollowUp,
    request: Request,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key", max_length=200),
    owner: uuid.UUID = Depends(current_owner),
) -> dict[str, Any]:
    """Funkcja dopisuje wiadomość do trwającego przebiegu; zakończony przebieg daje 409."""
    run = await _run(request, run_id, owner)
    if run.status not in ACTIVE_STATUSES:
        raise HTTPException(status.HTTP_409_CONFLICT, "Przebieg już się zakończył.")
    message = SendMessage(text=payload.text, file_ids=payload.file_refs, voice=False)
    result = await submit_message(request, run.conversation_id, message, owner, idempotency_key)
    return _accepted(result)


async def _run(request: Request, run_id: uuid.UUID, owner: uuid.UUID) -> Run:
    """Przebieg z rozmowy należącej do ``owner``; cudzy daje 404 jak nieistniejący."""
    database: Database = request.app.state.database
    async with database.session() as session:
        run = await session.get(Run, run_id)
        if run is not None:
            conversation = await session.get(Conversation, run.conversation_id)
    if run is None or conversation is None or conversation.owner_id != owner:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zadania.")
    return run


@router.get("/{run_id}")
async def get_run(
    run_id: uuid.UUID, request: Request, owner: uuid.UUID = Depends(current_owner)
) -> dict[str, Any]:
    """Funkcja zwraca stan przebiegu w polach kontraktu; oczekujący podaje też miejsce w kolejce."""
    run = await _run(request, run_id, owner)
    return {
        **run_state(run),
        "queue_position": await run_queue.position(request.app.state.database, run),
    }


@router.post("/{run_id}/cancel")
async def cancel_run(
    run_id: uuid.UUID, request: Request, owner: uuid.UUID = Depends(current_owner)
) -> dict[str, str]:
    """Zgłasza anulowanie zadania (oczekujące jest anulowane od razu)."""
    await _run(request, run_id, owner)
    database: Database = request.app.state.database
    async with database.session() as session:
        await session.execute(
            update(Run)
            .where(Run.id == run_id, Run.status == "queued")
            .values(status="cancelled", error="Zadanie anulowane.")
        )
        await session.execute(update(Run).where(Run.id == run_id).values(cancel_requested=True))
        current = await session.scalar(select(Run.status).where(Run.id == run_id))
        if current == "cancelled":
            session.add(
                RunEvent(run_id=run_id, type="run.cancelled", data={"error": "Zadanie anulowane."})
            )
    if current == "cancelled":
        await request.app.state.events.notify(run_id)
    return {"status": current or "unknown"}


def _sse(event_id: int, event_type: str, data: dict[str, Any]) -> str:
    payload = json.dumps(data, ensure_ascii=False, default=str)
    return f"id: {event_id}\nevent: {event_type}\ndata: {payload}\n\n"


@router.get("/{run_id}/events")
async def run_events(
    run_id: uuid.UUID,
    request: Request,
    after: int = 0,
    last_event_id: str | None = Header(None),
    owner: uuid.UUID = Depends(current_owner),
) -> StreamingResponse:
    """Funkcja zwraca strumień zdarzeń zadania; wznawia go od ``Last-Event-ID`` lub parametru
    ``after``."""
    await _run(request, run_id, owner)
    database: Database = request.app.state.database
    bus: EventBus = request.app.state.events
    start = max(after, int(last_event_id) if last_event_id and last_event_id.isdigit() else 0)

    async def stream() -> AsyncIterator[str]:
        cursor = start
        last_sent = time.monotonic()
        yield "retry: 2000\n\n"
        # Subskrypcja przed pierwszym odczytem bazy – żadne powiadomienie nie ginie.
        async with bus.listener(channel(run_id)) as wait:
            while True:
                if await request.is_disconnected():
                    return
                async with database.session() as session:
                    events = (
                        await session.scalars(
                            select(RunEvent)
                            .where(RunEvent.run_id == run_id, RunEvent.id > cursor)
                            .order_by(RunEvent.id)
                            .limit(500)
                        )
                    ).all()
                for event in events:
                    cursor = event.id
                    yield _sse(event.id, event.type, event.data or {})
                    if event.type in FINAL_EVENTS:
                        return
                if events:
                    last_sent = time.monotonic()
                    continue
                if time.monotonic() - last_sent > KEEPALIVE_SECONDS:
                    last_sent = time.monotonic()
                    yield ": keepalive\n\n"
                await wait(WAIT_SECONDS)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
