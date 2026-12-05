# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/conversations.py
# Responsibility:   Implements conversations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""API rozmów: lista, tworzenie, historia w postaci tur, wysyłanie wiadomości."""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from nexus_agent.db import (
    Conversation,
    Database,
    Message,
    Run,
    StoredFile,
    ToolCall,
)
from nexus_agent.engine import code_sessions, incognito
from nexus_agent.engine.code_workspaces import WorkspaceError, account_project
from nexus_agent.storage import FileStorage
from sqlalchemy import delete, func, select, update

from nexus_agent_api.access import Principal, current_owner, require_access
from nexus_agent_api.conversation_support import (
    ACTIVE_STATUSES,
    DANACO_NEXUS_2_ONE_SOURCE,
    DEFAULT_TITLE,
    CreateConversation,
    RenameConversation,
    conversation_description,
    database_of,
    file_payload,
    incognito_time,
    owned_conversation,
)
from nexus_agent_api.messages import router as messages_router
from nexus_agent_api.turns import build_turns

router = APIRouter(
    prefix="/api/conversations",
    tags=["conversations"],
    dependencies=[Depends(require_access)],
)


#: Tyle usuwana rozmowa czeka, aż proces roboczy zatrzyma jej zadanie. Zwykle trwa to
#: kilka sekund: prośba jest odczytywana co sekundę, a CLI ma 5 s na zakończenie.
STOPPING_BEFORE_DELETION_S = 20.0


STOPPING_EVERY_S = 0.5


@router.get("")
async def list_conversations(
    request: Request, owner: uuid.UUID = Depends(current_owner)
) -> list[dict[str, Any]]:
    """Funkcja zwraca rozmowy konta od najnowszej, z informacją o trwającym zadaniu (bez rozmów
    incognito)."""
    async with database_of(request).session() as session:
        rows = (
            await session.scalars(
                select(Conversation)
                .where(Conversation.owner_id == owner, Conversation.incognito.is_(False))
                .order_by(Conversation.updated_at.desc())
                .limit(500)
            )
        ).all()
        active = set(
            (
                await session.scalars(
                    select(Run.conversation_id)
                    .join(Conversation, Conversation.id == Run.conversation_id)
                    .where(Run.status.in_(ACTIVE_STATUSES), Conversation.owner_id == owner)
                )
            ).all()
        )
    return [conversation_description(row, row.id in active) for row in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: CreateConversation, request: Request, owner: uuid.UUID = Depends(current_owner)
) -> dict[str, Any]:
    """Tworzy rozmowę na koncie zalogowanego użytkownika."""
    principal: Principal = request.state.principal
    conversation = Conversation(
        owner_id=owner,
        title=(payload.title or DEFAULT_TITLE).strip() or DEFAULT_TITLE,
        meta={"zrodlo": DANACO_NEXUS_2_ONE_SOURCE, "klient": principal.client}
        if principal.delegated
        else {},
        incognito=payload.incognito,
    )
    async with database_of(request).session() as session:
        session.add(conversation)
    return conversation_description(conversation, False) | incognito_time(request, conversation)


@router.patch("/{conversation_id}")
async def rename_conversation(
    conversation_id: uuid.UUID,
    payload: RenameConversation,
    request: Request,
    owner: uuid.UUID = Depends(current_owner),
) -> dict[str, str]:
    """Zmienia tytuł rozmowy."""
    await owned_conversation(database_of(request), conversation_id, owner)
    async with database_of(request).session() as session:
        await session.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id)
            .values(title=payload.title.strip())
        )
    return {"id": str(conversation_id), "title": payload.title.strip()}


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: uuid.UUID, request: Request, owner: uuid.UUID = Depends(current_owner)
) -> dict[str, bool]:
    """Usuwa rozmowę wraz z jej plikami i wpisami w bazie wiedzy; trwające zadanie zatrzymuje.

    Rozmowa incognito traci też zapis sesji CLI — to jej zakończenie, po którym nic z niej nie
    zostaje.
    """
    database = database_of(request)
    storage: FileStorage = request.app.state.storage
    conversation = await owned_conversation(database, conversation_id, owner)
    if not await _stop_tasks(database, conversation_id):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Zadanie rozmowy jeszcze się zatrzymuje – usuń ją ponownie za chwilę.",
        )
    await _delete_session_tree(request, conversation, owner)
    indexed = await incognito.delete_conversation_files(database, storage, conversation_id)
    if conversation.incognito:
        # Identyfikator sesji CLI zapisuje przebieg, więc czytamy go dopiero po zatrzymaniu zadań.
        async with database.session() as session:
            cli_session = await session.scalar(
                select(Conversation.claude_session_id).where(Conversation.id == conversation_id)
            )
        await asyncio.to_thread(
            incognito.delete_cli_session_write, request.app.state.settings, cli_session
        )
    async with database.session() as session:
        await session.execute(delete(Conversation).where(Conversation.id == conversation_id))
    if indexed:
        knowledge = request.app.state.knowledge
        await asyncio.to_thread(lambda: [knowledge.delete(file_id) for file_id in indexed])
    return {"ok": True}


async def _delete_session_tree(
    request: Request, conversation: Conversation, owner: uuid.UUID
) -> None:
    """Usunięcie sesji Kodu z osobnym drzewem usuwa też drzewo robocze i gałąź sesji."""
    meta = conversation.meta or {}
    if meta.get("mode") != "code" or not meta.get("drzewo"):
        return
    try:
        root = account_project(request.app.state.settings, str(meta.get("workspace") or ""), owner)
    except WorkspaceError:
        return
    if root is not None:
        await code_sessions.delete_tree(request.app.state.settings, root, meta)


async def _stop_tasks(database: Database, conversation_id: uuid.UUID) -> bool:
    """Zatrzymuje zadania usuwanej rozmowy; ``True``, gdy żadne już nie trwa.

    Usunięcie rozmowy znaczy, że wyniku nikt nie odbierze, więc zadanie jest anulowane,
    zamiast blokować usunięcie. Anulowanie kończy CLI, a z nim piaskownicę ze wszystkim,
    co agent zostawił w tle. Zadanie z kolejki znika od razu; trwające zamyka proces
    roboczy, a usunięcie czeka na zapis tego zamknięcia (w tym naliczenie kredytów).
    """
    async with database.session() as session:
        await session.execute(
            update(Run)
            .where(Run.conversation_id == conversation_id, Run.status == "queued")
            .values(status="cancelled", error="Zadanie anulowane.")
        )
        await session.execute(
            update(Run)
            .where(Run.conversation_id == conversation_id, Run.status == "running")
            .values(cancel_requested=True)
        )
    end = time.monotonic() + STOPPING_BEFORE_DELETION_S
    while True:
        async with database.session() as session:
            running = await session.scalar(
                select(func.count())
                .select_from(Run)
                .where(Run.conversation_id == conversation_id, Run.status.in_(ACTIVE_STATUSES))
            )
        if not running or time.monotonic() >= end:
            return not running
        await asyncio.sleep(STOPPING_EVERY_S)


async def _load_history(
    database: Database, conversation_id: uuid.UUID
) -> tuple[list[Message], list[StoredFile], dict[uuid.UUID, Run], dict[str, ToolCall]]:
    """Funkcja zwraca wiadomości, pliki, zadania i wywołania narzędzi rozmowy."""
    async with database.session() as session:
        messages = (
            await session.scalars(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.id)
            )
        ).all()
        records = (
            await session.scalars(
                select(StoredFile)
                .where(StoredFile.conversation_id == conversation_id)
                .order_by(StoredFile.created_at)
            )
        ).all()
        runs = {
            run.id: run
            for run in (
                await session.scalars(
                    select(Run)
                    .where(Run.conversation_id == conversation_id)
                    .order_by(Run.created_at)
                )
            ).all()
        }
        calls = (
            {
                call.tool_use_id: call
                for call in (
                    await session.scalars(select(ToolCall).where(ToolCall.run_id.in_(list(runs))))
                ).all()
            }
            if runs
            else {}
        )
    return list(messages), list(records), runs, calls


async def _incognito_attachments(
    database: Database, owner: uuid.UUID, messages: list[Message], files: dict[str, dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Pliki rozmowy incognito: ta rozmowa nie przypina plików konta (``send_message``), a wypowiedź
    ma je pokazać."""
    attachments = dict(files)
    foreign = {
        uuid.UUID(fid)
        for message in messages
        for fid in (message.meta or {}).get("file_ids", [])
        if fid not in files
    }
    if foreign:
        async with database.session() as session:
            for record in await session.scalars(
                select(StoredFile).where(StoredFile.id.in_(foreign), StoredFile.owner_id == owner)
            ):
                attachments[str(record.id)] = file_payload(record)
    return attachments


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: uuid.UUID, request: Request, owner: uuid.UUID = Depends(current_owner)
) -> dict[str, Any]:
    """Funkcja zwraca rozmowę z historią tur, plikami i stanem bieżącego zadania."""
    database = database_of(request)
    conversation = await owned_conversation(database, conversation_id, owner)
    messages, records, runs, calls = await _load_history(database, conversation_id)
    files = {str(record.id): file_payload(record) for record in records}
    attachments = files
    if conversation.incognito:
        attachments = await _incognito_attachments(database, owner, messages, files)
    active = next((run for run in runs.values() if run.status in ACTIVE_STATUSES), None)
    return {
        "id": str(conversation.id),
        "title": conversation.title,
        "zrodlo": (conversation.meta or {}).get("zrodlo", ""),
        "incognito": bool(conversation.incognito),
        "turns": build_turns(messages, attachments, calls, runs),
        "files": list(files.values()),
        "active_run": {"id": str(active.id), "status": active.status} if active else None,
    } | incognito_time(request, conversation)


router.include_router(messages_router)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
