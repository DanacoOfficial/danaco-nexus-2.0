# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/trash.py
# Responsibility:   Implements the trash routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Trasy kosza dysku konta (``/api/cloud/v1/trash``) nad koszem Nextclouda.

Element kosza ma identyfikator nadany przez Nextcloud (nazwa z przyrostkiem ``.d<czas>``).
Przywrócenie wraca do pierwotnej lokalizacji i sprawdza wolne miejsce konta, bo przywrócony
element znów liczy się do zajętości plików. Trwałe usunięcie i opróżnienie kosza zapisują
wpis ``audit_log`` w transakcji obejmującej wywołanie Nextclouda (ADR 0013, rozdział 8), a
opróżnienie wymaga logowania nie starszego niż ``REAUTH_SECONDS``.
"""

import re
import time
from datetime import datetime
from typing import Annotated, Final

from fastapi import APIRouter, Path, Query, Request, Response
from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.tokens import TokenClaims
from nexus_events.envelope import build_event
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_cloud import audit
from nexus_cloud.api.files import (
    Reader,
    Writer,
    client_for,
    decode_cursor,
    encode_cursor,
    ensure_space,
)
from nexus_cloud.nextcloud.webdav import TrashItem
from nexus_cloud.runtime import Runtime

router = APIRouter()

#: Strona kosza ma domyślnie tyle pozycji.
DEFAULT_LIMIT: Final = 100

#: Strona kosza ma najwyżej tyle pozycji.
MAX_LIMIT: Final = 500

#: Identyfikator elementu kosza jest jedną nazwą bez ukośnika i znaków sterujących.
ITEM_ID: Final = re.compile(r"^(?!\.{1,2}$)[^/\x00-\x1f\x7f]{1,512}$")

ItemId = Annotated[str, Path(min_length=1, max_length=512)]

#: Opróżnienie kosza wymaga logowania nie starszego niż tyle sekund (ADR 0013, rozdział 8.3).
REAUTH_SECONDS: Final = 600


class TrashEntry(BaseModel):
    """Model opisuje element kosza."""

    item_id: str
    name: str
    original_path: str
    type: str
    size_bytes: int
    deleted_at: datetime


class TrashPage(BaseModel):
    """Model zawiera stronę kosza i kursor następnej strony."""

    items: list[TrashEntry]
    next_cursor: str | None


class Restored(BaseModel):
    """Model opisuje przywrócony element."""

    item_id: str
    original_path: str


def _entry(item: TrashItem) -> TrashEntry:
    return TrashEntry(
        item_id=item.item_id,
        name=item.name,
        original_path=item.original_path,
        type="folder" if item.is_folder else "file",
        size_bytes=item.size,
        deleted_at=item.deleted_at,
    )


def _checked(item_id: str) -> str:
    if not ITEM_ID.match(item_id):
        raise ProblemError("not-found", "Nie ma takiego elementu w koszu.")
    return item_id


@router.get("/trash")
async def list_trash(
    request: Request,
    caller: Reader,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> TrashPage:
    client = await client_for(request, caller)
    items = await client.trash_items()
    start = decode_cursor(cursor)
    following = start + limit
    return TrashPage(
        items=[_entry(item) for item in items[start:following]],
        next_cursor=encode_cursor(following) if following < len(items) else None,
    )


@router.post("/trash/{item_id}/restore")
async def restore(request: Request, caller: Writer, item_id: ItemId) -> Restored:
    client = await client_for(request, caller)
    wanted = _checked(item_id)
    found = next((item for item in await client.trash_items() if item.item_id == wanted), None)
    if found is None:
        raise ProblemError("not-found", "Nie ma takiego elementu w koszu.")
    await ensure_space(client, found.size)
    await client.restore(wanted)
    return Restored(item_id=wanted, original_path=found.original_path)


def _require_fresh_login(caller: TokenClaims) -> None:
    auth_time = caller.raw.get("auth_time")
    if not isinstance(auth_time, int) or time.time() - auth_time > REAUTH_SECONDS:
        raise ProblemError(
            "authentication-required",
            "Opróżnienie kosza wymaga ponownego zalogowania.",
            reason="reauthentication",
        )


async def publish_purged(
    request: Request, session: AsyncSession, sub: str, items: list[TrashItem]
) -> None:
    """Funkcja publikuje ``cloud.file.purged`` dla elementów trwale usuniętych z kosza."""
    runtime: Runtime = request.app.state.runtime
    for item in items:
        envelope = build_event(
            "cloud.file.purged",
            source="nexus-cloud/api",
            subject=sub,
            data={
                "object_id": str(item.file_id or item.item_id),
                "node_type": "folder" if item.is_folder else "file",
                "trash_item_id": item.item_id,
            },
            request_id=audit.request_id_of(request),
        )
        await runtime.outbox.add(session, envelope)


@router.delete("/trash/{item_id}", status_code=204)
async def delete_item(request: Request, caller: Writer, item_id: ItemId) -> Response:
    client = await client_for(request, caller)
    wanted = _checked(item_id)
    found = next((item for item in await client.trash_items() if item.item_id == wanted), None)
    if found is None:
        raise ProblemError("not-found", "Nie ma takiego elementu w koszu.")
    entry = audit.AuditEntry(
        action="file.deleted_permanently",
        subject_sub=caller.sub,
        actor_id=caller.sub,
        target_type="folder" if found.is_folder else "file",
        target_id=wanted,
        details={"size_bytes": found.size},
        auth_context=audit.auth_context_of(caller),
        request_id=audit.request_id_of(request),
    )
    runtime: Runtime = request.app.state.runtime
    async with runtime.sessions() as session, session.begin():
        await audit.record(session, entry)
        await publish_purged(request, session, caller.sub, [found])
        await client.purge(wanted)
    return Response(status_code=204)


@router.delete("/trash", status_code=204)
async def empty(request: Request, caller: Writer) -> Response:
    _require_fresh_login(caller)
    client = await client_for(request, caller)
    items = await client.trash_items()
    count = len(items)
    entry = audit.AuditEntry(
        action="trash.emptied",
        subject_sub=caller.sub,
        actor_id=caller.sub,
        details={"items": count},
        auth_context=audit.auth_context_of(caller),
        request_id=audit.request_id_of(request),
    )
    runtime: Runtime = request.app.state.runtime
    async with runtime.sessions() as session, session.begin():
        await audit.record(session, entry)
        await publish_purged(request, session, caller.sub, items)
        await client.empty_trash()
    return Response(status_code=204)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
