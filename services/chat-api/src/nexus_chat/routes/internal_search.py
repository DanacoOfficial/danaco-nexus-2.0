# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/routes/internal_search.py
# Responsibility:   Implements internal_search.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy wewnętrzne dla Nexus Search i centrum powiadomień.

`nexus-search-service` czyta dokumenty wiadomości (`search-documents`) i grupy udostępnień
rozmów (`search-acl-groups`); `nexus-home-service` czyta podgląd powiadomienia
(`notification-previews`) z treścią skróconą do 120 znaków i polem `recipient_active`.
"""

import base64
import uuid
from datetime import UTC, datetime
from typing import Annotated, Any, Final

from fastapi import APIRouter, Depends, Query, Request, Response
from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.tokens import TokenClaims

from nexus_chat.auth import internal_client
from nexus_chat.broker import fanout
from nexus_chat.runtime import Runtime
from nexus_chat.service import indexing

router = APIRouter()

MAX_LIMIT: Final = 500
DEFAULT_LIMIT: Final = 100
REQUEST_KIND: Final = "chat.request.created"

_indexer, _INDEXER_EXTRA = internal_client(["nexus-search-service"])
Indexer = Annotated[TokenClaims, Depends(_indexer)]
_notifier, _NOTIFIER_EXTRA = internal_client(["nexus-home-service"])
Notifier = Annotated[TokenClaims, Depends(_notifier)]


def _runtime(request: Request) -> Runtime:
    runtime: Runtime = request.app.state.runtime
    return runtime


def _encode(*parts: str) -> str:
    return base64.urlsafe_b64encode("|".join(parts).encode()).decode().rstrip("=")


def _decode(cursor: str | None, parts: int) -> list[str] | None:
    if cursor is None:
        return None
    try:
        decoded = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)).decode().split("|")
    except ValueError:
        decoded = []
    if len(decoded) != parts:
        raise ProblemError(
            "validation-failed",
            "Kursor jest niepoprawny.",
            errors=[{"pointer": "/cursor", "detail": "niepoprawny kursor"}],
        )
    return decoded


@router.get("/search-documents/{message_id}", openapi_extra=_INDEXER_EXTRA)
async def search_document(
    request: Request, caller: Indexer, message_id: uuid.UUID, user_id: uuid.UUID
) -> dict[str, Any]:
    async with _runtime(request).sessions() as session:
        return await indexing.message_document(session, str(message_id), str(user_id))


@router.get("/search-documents", openapi_extra=_INDEXER_EXTRA)
async def search_documents(
    request: Request,
    caller: Indexer,
    user_id: uuid.UUID,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> dict[str, Any]:
    after = _decode(cursor, 1)
    async with _runtime(request).sessions() as session:
        found = await indexing.authored_documents(
            session, str(user_id), after[0] if after else None, limit + 1
        )
    page = found[:limit]
    more = len(found) > limit
    return {
        "items": page,
        "next_cursor": _encode(page[-1]["source_id"]) if more and page else None,
    }


@router.get("/search-acl-groups", openapi_extra=_INDEXER_EXTRA)
async def search_acl_groups(
    request: Request,
    caller: Indexer,
    user_id: uuid.UUID | None = None,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> dict[str, Any]:
    """Trasa zwraca klucze grup konta (`user_id`) albo wszystkie pary `{group_key,
    member_user_id}` do uzgadniania nocnego."""
    async with _runtime(request).sessions() as session:
        if user_id is not None:
            return {
                "user_id": str(user_id),
                "groups": await indexing.group_keys(session, str(user_id)),
            }
        after = _decode(cursor, 2)
        found = await indexing.group_pairs(
            session, (after[0], after[1]) if after else None, limit + 1
        )
    page = found[:limit]
    more = len(found) > limit
    return {
        "items": [
            {"group_key": indexing.group_key(conversation), "member_user_id": member}
            for conversation, member in page
        ],
        "next_cursor": _encode(*page[-1]) if more and page else None,
    }


@router.get("/notification-previews/{object_id}", openapi_extra=_NOTIFIER_EXTRA)
async def notification_preview(
    request: Request,
    response: Response,
    caller: Notifier,
    object_id: uuid.UUID,
    user_id: uuid.UUID,
    kind: str | None = None,
) -> dict[str, Any]:
    """Trasa zwraca podgląd wiadomości (`chat.message.created`) albo prośby o rozmowę
    (`chat.request.created`, `object_id` = rozmowa) dla odbiorcy `user_id`."""
    runtime = _runtime(request)
    response.headers["Cache-Control"] = "no-store"
    preview: dict[str, Any] = {
        "object_id": str(object_id),
        "sub": str(user_id),
        "recipient_active": await fanout.is_online(runtime, str(user_id)),
        "sensitive": False,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "starts_at": None,
    }
    async with runtime.sessions() as session:
        if kind == REQUEST_KIND:
            await indexing.require_request(session, str(object_id), str(user_id))
            return {**preview, "actor": None, "title": indexing.REQUEST_TITLE, "body": None}
        message, title = await indexing.message_preview(session, str(object_id), str(user_id))
    return {
        **preview,
        "actor": None,
        "title": title,
        "body": indexing.preview_body(message),
    }


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
