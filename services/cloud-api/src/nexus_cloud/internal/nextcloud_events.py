# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/internal/nextcloud_events.py
# Responsibility:   Receives Nextcloud webhooks and publishes cloud file events.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odbiór webhooków Nextclouda (``POST /api/cloud/v1/internal/nextcloud-events``).

Aplikacja ``webhook_listeners`` Nextclouda wysyła zdarzenia plików z nagłówkiem
``X-Nexus-Webhook-Secret``; wartość pochodzi z pliku wskazanego zmienną
``DANACO_NEXUS_2_CLOUD_WEBHOOK_SECRET_FILE`` i jest porównywana w czasie stałym. Bez tej zmiennej
trasa odpowiada 404. Zdarzenia Nextclouda przechodzą na typy ``cloud.*``:

- ``NodeCreatedEvent`` na ``cloud.file.created`` albo ``cloud.folder.created``,
- ``NodeWrittenEvent`` na ``cloud.file.updated``,
- ``NodeRenamedEvent`` na ``cloud.file.moved``,
- ``NodeDeletedEvent`` na ``cloud.file.deleted``,
- ``NodeRestoredEvent`` na ``cloud.file.restored``.

Metadane (rozmiar, typ, ``etag``, folder nadrzędny) usługa odczytuje przez WebDAV konta, bo
webhook podaje tylko identyfikator i ścieżkę węzła. Klucz webhooka w tabeli
``nextcloud_webhook_receipts`` sprawia, że powtórzony webhook nie tworzy drugiego zdarzenia.
Każde przyjęte zdarzenie oznacza konto do pomiaru składowej ``cloud`` i usuwa stan przestrzeni z
pamięci Valkey. Elementy spoza ``/<uid>/files/`` i konta spoza tabeli ``cloud_accounts`` są
pomijane.
"""

import hmac
from typing import Annotated, Any, Final

from fastapi import APIRouter, Header, Request, Response
from nexus_api_contracts.internal_routes import CLIENTS_EXTENSION
from nexus_api_contracts.problems import ProblemError
from nexus_events.envelope import build_event
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_cloud.files import paths
from nexus_cloud.nextcloud.webdav import DavClient, Entry
from nexus_cloud.runtime import Runtime

router = APIRouter()

SOURCE: Final = "nexus-cloud/worker"
#: Trasę wywołuje wyłącznie Nextcloud (``webhook_listeners``) z sekretem w nagłówku.
CALLERS: Final = {CLIENTS_EXTENSION: ["nextcloud"]}
EVENT_PREFIX: Final = "OCP\\Files\\Events\\Node\\"

_RECEIPT: Final = text(
    "INSERT INTO app.nextcloud_webhook_receipts (nextcloud_event_key) VALUES (:key) "
    "ON CONFLICT DO NOTHING RETURNING nextcloud_event_key"
)
_PREVIOUS: Final = text("SELECT etag FROM app.nextcloud_file_state WHERE file_id = :file_id")
_REMEMBER: Final = text(
    "INSERT INTO app.nextcloud_file_state (file_id, user_id, etag) VALUES (:file_id, :sub, :etag) "
    "ON CONFLICT (file_id) DO UPDATE SET etag = excluded.etag, updated_at = now()"
)
_KNOWN: Final = text("SELECT 1 FROM app.cloud_accounts WHERE sub = :sub")
_FORGET: Final = text("DELETE FROM app.nextcloud_file_state WHERE file_id = :file_id")
_MARK: Final = text(
    "UPDATE app.storage_usage_reports SET pending_since = coalesce(pending_since, now()) "
    "WHERE user_id = :sub"
)


class WebhookNode(BaseModel):
    id: int | str | None = None
    path: str | None = None


class WebhookEvent(BaseModel):
    model_config = {"extra": "allow"}

    node: WebhookNode | None = None
    source: WebhookNode | None = None
    target: WebhookNode | None = None


class WebhookUser(BaseModel):
    uid: str


class Webhook(BaseModel):
    """Model opisuje webhook ``webhook_listeners``: konto, czas i zdarzenie z klasą PHP."""

    user: WebhookUser
    time: int | None = None
    event: dict[str, Any]


def _check_secret(request: Request, given: str | None) -> None:
    runtime: Runtime = request.app.state.runtime
    expected = runtime.settings.webhook_secret
    if expected is None:
        raise ProblemError("not-found", "Odbiór webhooków nie jest skonfigurowany.")
    if given is None or not hmac.compare_digest(given.encode(), expected.encode()):
        raise ProblemError(
            "authentication-required", "Nieprawidłowy sekret webhooka.", reason="token_invalid"
        )


def _account_path(uid: str, raw: str | None) -> str | None:
    """Funkcja zamienia ścieżkę Nextclouda ``/<uid>/files/…`` na ścieżkę kanoniczną konta."""
    prefix = f"/{uid}/files"
    if raw is None or not (raw == prefix or raw.startswith(prefix + "/")):
        return None
    return paths.normalize(raw.removeprefix(prefix) or "/")


async def _parent_id(client: DavClient, path: str) -> str:
    return str((await client.info(paths.parent(path))).file_id)


async def _info(client: DavClient, path: str) -> Entry | None:
    try:
        return await client.info(path)
    except ProblemError as error:
        if error.code == "not-found":
            return None
        raise


async def _created(
    session: AsyncSession, client: DavClient, uid: str, path: str
) -> tuple[str, dict[str, Any], str] | None:
    entry = await _info(client, path)
    if entry is None:
        return None
    parent = await _parent_id(client, path)
    if entry.is_folder:
        return "cloud.folder.created", {"object_id": str(entry.file_id), "parent_id": parent}, ""
    await session.execute(_REMEMBER, {"file_id": entry.file_id, "sub": uid, "etag": entry.etag})
    data = {
        "object_id": str(entry.file_id),
        "node_type": "file",
        "size_bytes": entry.size,
        "mime_type": entry.mime,
        "parent_id": parent,
        "etag": entry.etag,
    }
    return "cloud.file.created", data, entry.etag


async def _written(
    session: AsyncSession, client: DavClient, uid: str, path: str
) -> tuple[str, dict[str, Any], str] | None:
    entry = await _info(client, path)
    if entry is None or entry.is_folder:
        return None
    previous = (await session.execute(_PREVIOUS, {"file_id": entry.file_id})).scalar()
    await session.execute(_REMEMBER, {"file_id": entry.file_id, "sub": uid, "etag": entry.etag})
    data = {
        "object_id": str(entry.file_id),
        "node_type": "file",
        "size_bytes": entry.size,
        "mime_type": entry.mime,
        "parent_id": await _parent_id(client, path),
        "etag": entry.etag,
        "previous_etag": previous or "",
    }
    return "cloud.file.updated", data, entry.etag


async def _deleted(
    session: AsyncSession, client: DavClient, file_id: str, path: str
) -> tuple[str, dict[str, Any], str]:
    removed = [item for item in await client.trash_items() if item.original_path == path]
    newest = max(removed, key=lambda item: item.deleted_at) if removed else None
    await session.execute(_FORGET, {"file_id": int(file_id)})
    data = {
        "object_id": file_id,
        "node_type": "folder" if newest is not None and newest.is_folder else "file",
        "trash_item_id": newest.item_id if newest is not None else None,
        "parent_id": await _parent_id(client, path),
    }
    return "cloud.file.deleted", data, newest.item_id if newest is not None else ""


async def _restored(client: DavClient, path: str) -> tuple[str, dict[str, Any], str] | None:
    entry = await _info(client, path)
    if entry is None:
        return None
    data = {
        "object_id": str(entry.file_id),
        "node_type": "folder" if entry.is_folder else "file",
        "parent_id": await _parent_id(client, path),
    }
    return "cloud.file.restored", data, entry.etag


async def _moved(
    client: DavClient, uid: str, event: WebhookEvent
) -> tuple[str, dict[str, Any], str] | None:
    source = _account_path(uid, event.source.path if event.source else None)
    target = _account_path(uid, event.target.path if event.target else None)
    if source is None or target is None:
        return None
    entry = await _info(client, target)
    if entry is None:
        return None
    data = {
        "object_id": str(entry.file_id),
        "node_type": "folder" if entry.is_folder else "file",
        "old_parent_id": await _parent_id(client, source),
        "new_parent_id": await _parent_id(client, target),
    }
    return "cloud.file.moved", data, f"{source}>{target}"


async def _translate(
    session: AsyncSession, client: DavClient, uid: str, kind: str, event: WebhookEvent
) -> tuple[str, dict[str, Any], str] | None:
    if kind == "NodeRenamedEvent":
        return await _moved(client, uid, event)
    node = event.node
    path = _account_path(uid, node.path if node else None)
    if node is None or path is None or path == paths.ROOT:
        return None
    if kind == "NodeCreatedEvent":
        return await _created(session, client, uid, path)
    if kind == "NodeWrittenEvent":
        return await _written(session, client, uid, path)
    if kind == "NodeDeletedEvent" and node.id is not None:
        return await _deleted(session, client, str(node.id), path)
    if kind == "NodeRestoredEvent":
        return await _restored(client, path)
    return None


@router.post("/nextcloud-events", status_code=204, openapi_extra=CALLERS)
async def receive_webhook(
    request: Request,
    body: Webhook,
    secret: Annotated[str | None, Header(alias="X-Nexus-Webhook-Secret")] = None,
) -> Response:
    _check_secret(request, secret)
    runtime: Runtime = request.app.state.runtime
    kind = str(body.event.get("class", "")).removeprefix(EVENT_PREFIX)
    event = WebhookEvent.model_validate(body.event)
    uid = body.user.uid
    async with runtime.sessions() as session:
        known = (await session.execute(_KNOWN, {"sub": uid})).first() is not None
    if not known:
        # Konto spoza Nexusa (na przykład administracyjne) nie może zostać założone ani zmienione.
        return Response(status_code=204)
    client = await runtime.files(uid)
    async with runtime.sessions() as session, session.begin():
        translated = await _translate(session, client, uid, kind, event)
        if translated is None:
            return Response(status_code=204)
        event_type, data, marker = translated
        key = f"{event_type}:{data['object_id']}:{marker or body.time}"
        if (await session.execute(_RECEIPT, {"key": key})).first() is None:
            return Response(status_code=204)
        envelope = build_event(event_type, source=SOURCE, subject=uid, data=data, request_id=None)
        await runtime.outbox.add(session, envelope)
        await session.execute(_MARK, {"sub": uid})
    await runtime.valkey.delete(f"cloud:quota:{uid}")
    return Response(status_code=204)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
