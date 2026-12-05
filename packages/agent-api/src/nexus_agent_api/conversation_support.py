# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/conversation_support.py
# Responsibility:   Implements conversation_support.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wspólne elementy API rozmów: stałe, modele żądań, opisy rozmów i dostęp do rozmowy
właściciela."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import HTTPException, Request, status
from nexus_agent.account_services import (
    AccountServices,
    PlanLimits,
)
from nexus_agent.db import (
    Conversation,
    Database,
    StoredFile,
)
from pydantic import BaseModel, Field

DEFAULT_TITLE = "Nowa rozmowa"


ACTIVE_STATUSES = ("queued", "running")


SITE_CONTEXT_CHARS = 60_000


DANACO_NEXUS_2_ONE_SOURCE = "nexus-one"


def task_count(count: int) -> str:
    """Funkcja zwraca liczebnik w polskiej odmianie: „1 zadanie”, „4 zadania”, „8 zadań”."""
    if count == 1:
        return "1 zadanie"
    if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        return f"{count} zadania"
    return f"{count} zadań"


def task_limit_message(running: int, limits: PlanLimits, in_group: bool, higher_plan: bool) -> str:
    """Odmowa przy pełnym limicie zadań naraz: ile trwa, gdzie to zobaczyć i co dalej.

    „Wyższy plan” pada tylko wtedy, gdy taki plan jest w sprzedaży (`wyzszy_plan`) —
    inaczej odsyłamy klienta do czegoś, czego nie może kupić.
    """
    scope = " w całej grupie" if in_group else ""
    start = (
        f"Plan {limits.plan_name} pozwala na {task_count(limits.parallel_runs)} naraz{scope}, "
        f"a w toku jest już {running}. "
    )
    if higher_plan:
        return (
            start
            + "Poczekaj, aż któreś się zakończy (lista jest w panelu „Zadania w toku”), "
            + "albo przejdź na wyższy plan."
        )
    return start + "Poczekaj, aż któreś się zakończy – lista jest w panelu „Zadania w toku”."


class CreateConversation(BaseModel):
    title: str | None = Field(None, max_length=200)
    incognito: bool = Field(
        False,
        description="Poza listą, eksportem i bazą wiedzy; znika po zakończeniu lub bezczynności.",
    )


class RenameConversation(BaseModel):
    title: str = Field(min_length=1, max_length=200)


def file_payload(record: StoredFile) -> dict[str, Any]:
    """Funkcja zwraca opis pliku dla interfejsu."""
    return {
        "id": str(record.id),
        "name": record.name,
        "mime": record.mime,
        "size": record.size,
        "origin": record.origin,
        "created_at": record.created_at.isoformat(),
        "indexed": record.indexed,
        "description": (record.meta or {}).get("description", ""),
    }


def database_of(request: Request) -> Database:
    return request.app.state.database


def services_of(request: Request) -> AccountServices:
    return request.app.state.account_services


def incognito_time(request: Request, conversation: Conversation) -> dict[str, int]:
    """Po ilu minutach bez aktywności rozmowa incognito znika (dla oznaczenia trybu w kliencie)."""
    if not conversation.incognito:
        return {}
    return {"incognito_idle_min": max(1, request.app.state.settings.incognito_idle_min)}


def conversation_description(conversation: Conversation, active: bool) -> dict[str, Any]:
    """Funkcja zwraca pozycję rozmowy na liście i w odpowiedzi na jej utworzenie."""
    return {
        "id": str(conversation.id),
        "title": conversation.title,
        "updated_at": conversation.updated_at.isoformat(),
        "active": active,
        "zrodlo": (conversation.meta or {}).get("zrodlo", ""),
        "incognito": bool(conversation.incognito),
    }


async def owned_conversation(
    database: Database, conversation_id: uuid.UUID, owner: uuid.UUID
) -> Conversation:
    """Funkcja zwraca rozmowę należącą do ``owner``.

    Cudza rozmowa daje 404, a nie 403: inaczej sam kod odpowiedzi potwierdzałby, że
    rozmowa o takim identyfikatorze istnieje.
    """
    async with database.session() as session:
        conversation = await session.get(Conversation, conversation_id)
    if conversation is None or conversation.owner_id != owner:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono rozmowy.")
    return conversation

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
