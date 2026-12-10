# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/internal/service_files.py
# Responsibility:   Implements the service file routes used by other Nexus services.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy usługowe plików (``/api/cloud/v1/internal/users/{sub}/…``, port wewnętrzny).

Klient usługowy (token ``client_credentials``, zakres ``nexus.cloud.internal``) działa w koncie
użytkownika ``sub`` wyłącznie w korzeniach folderów i operacjach przypisanych mu w pliku
``service_clients.json``. Plik spoza korzeni daje 404, operacja spoza listy daje 403. Zapis
sprawdza rozmiar i wolne miejsce przed odczytem treści, liczy SHA-256 i skanuje treść w clamd.
Usunięcie zapisuje wpis ``audit_log`` z klientem jako wykonawcą. Zapis jednym żądaniem
przyjmuje najwyżej ``MAX_SINGLE_UPLOAD`` bajtów.
"""

import hashlib
import json
import uuid
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Annotated, Final, Literal

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import StreamingResponse
from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.tokens import TokenClaims
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from nexus_cloud import audit, auth
from nexus_cloud.api.files import (
    MAX_SINGLE_UPLOAD,
    decode_cursor,
    encode_cursor,
    ensure_space,
    scan_content,
)
from nexus_cloud.api.quota import Quota, current_usage
from nexus_cloud.api.trash import publish_purged
from nexus_cloud.files import paths
from nexus_cloud.nextcloud.webdav import DavClient, Entry
from nexus_cloud.runtime import Runtime

CLIENTS_FILE: Final = Path(__file__).resolve().parent / "service_clients.json"
DEFAULT_LIMIT: Final = 100
MAX_LIMIT: Final = 500
MAX_RENAMES: Final = 100


@dataclass(frozen=True)
class ClientPolicy:
    """Klasa opisuje korzenie folderów, operacje i limit pliku klienta usługowego."""

    roots: tuple[str, ...]
    operations: frozenset[str]
    max_bytes: int | None


@cache
def policies() -> dict[str, ClientPolicy]:
    """Funkcja wczytuje przypisania klientów usługowych z ``service_clients.json``."""
    document = json.loads(CLIENTS_FILE.read_text(encoding="utf-8"))
    return {
        client: ClientPolicy(
            roots=tuple(paths.normalize(root) for root in entry["roots"]),
            operations=frozenset(entry["operations"]),
            max_bytes=entry["max_bytes"],
        )
        for client, entry in document["clients"].items()
    }


_dependency, CLIENTS_EXTRA = auth.internal_client(sorted(policies()))
Service = Annotated[TokenClaims, Depends(_dependency)]

router = APIRouter()


def _policy(caller: TokenClaims, operation: str) -> ClientPolicy:
    policy = policies()[str(caller.client_id)]
    if operation not in policy.operations:
        raise ProblemError(
            "forbidden",
            "Klient usługowy nie ma prawa do tej operacji.",
            reason="client_not_allowed",
        )
    return policy


def _inside(policy: ClientPolicy, path: str) -> bool:
    return any(path == root or path.startswith(root + "/") for root in policy.roots)


def _target(policy: ClientPolicy, relative: str) -> str:
    """Funkcja zwraca ścieżkę w pierwszym korzeniu klienta dla ścieżki względnej."""
    inner = paths.normalize(relative)
    return policy.roots[0] + ("" if inner == paths.ROOT else inner)


async def _client(request: Request, sub: uuid.UUID) -> DavClient:
    runtime: Runtime = request.app.state.runtime
    return await runtime.files(str(sub))


async def _owned(client: DavClient, policy: ClientPolicy, file_id: int) -> Entry:
    try:
        entry = await client.by_id(file_id)
    except ProblemError as error:
        if error.code == "not-found":
            raise ProblemError("not-found", "Nie ma takiego pliku.") from error
        raise
    if not _inside(policy, entry.path):
        raise ProblemError("not-found", "Nie ma takiego pliku.")
    return entry


async def _ensure_folders(client: DavClient, folder: str) -> None:
    current = ""
    for segment in [part for part in folder.split("/") if part]:
        current += "/" + segment
        try:
            await client.make_folder(current)
        except ProblemError as error:
            if error.code != "conflict":
                raise


async def _free_name(client: DavClient, target: str, conflict: str) -> str:
    stem, dot, extension = paths.name(target).rpartition(".")
    if not dot:
        stem, extension = extension, ""
    candidate = target
    for number in range(2, MAX_RENAMES + 2):
        try:
            await client.info(candidate)
        except ProblemError as error:
            if error.code == "not-found":
                return candidate
            raise
        if conflict == "fail":
            raise ProblemError("conflict", "Plik o tej nazwie już istnieje.", conflict="state")
        suffix = f".{extension}" if dot else ""
        candidate = f"{paths.parent(target).rstrip('/')}/{stem} ({number}){suffix}"
    raise ProblemError("conflict", "Nie znaleziono wolnej nazwy pliku.", conflict="state")


class ServiceWritten(BaseModel):
    """Model opisuje plik zapisany trasą usługową."""

    file_id: int
    path: str
    etag: str
    size_bytes: int
    sha256: str


class ServiceFile(BaseModel):
    """Model opisuje metadane pliku albo folderu dla klienta usługowego."""

    file_id: int
    path: str
    type: Literal["file", "folder"]
    mime: str
    size_bytes: int
    etag: str
    parent_id: int | None
    ancestor_ids: list[int]
    mtime: str


class ServicePage(BaseModel):
    """Model zawiera stronę folderu i kursor następnej strony."""

    items: list[ServiceFile]
    next_cursor: str | None


class ServiceFolderRequest(BaseModel):
    path: str = Field(min_length=1)


def _limit(policy: ClientPolicy) -> int:
    if policy.max_bytes is None:
        return MAX_SINGLE_UPLOAD
    return min(policy.max_bytes, MAX_SINGLE_UPLOAD)


async def _describe(client: DavClient, policy: ClientPolicy, entry: Entry) -> ServiceFile:
    ancestors: list[int] = []
    folder = paths.parent(entry.path)
    while _inside(policy, folder):
        ancestors.append((await client.info(folder)).file_id)
        folder = paths.parent(folder)
    return ServiceFile(
        file_id=entry.file_id,
        path=entry.path,
        type="folder" if entry.is_folder else "file",
        mime=entry.mime,
        size_bytes=entry.size,
        etag=entry.etag,
        parent_id=ancestors[0] if ancestors else None,
        ancestor_ids=ancestors,
        mtime=entry.modified.isoformat(),
    )


@router.post("/users/{sub}/files", status_code=201, openapi_extra=CLIENTS_EXTRA)
async def service_write(
    request: Request,
    caller: Service,
    sub: uuid.UUID,
    target_path: Annotated[str, Header(alias="X-Target-Path", min_length=1)],
    content_length: Annotated[int, Header(alias="Content-Length", ge=0)],
    expected_sha256: Annotated[str | None, Header(alias="X-Content-Sha256")] = None,
    conflict: Annotated[Literal["rename", "fail"], Header(alias="X-Conflict")] = "fail",
) -> ServiceWritten:
    policy = _policy(caller, "write")
    limit = _limit(policy)
    if content_length > limit:
        raise ProblemError("payload-too-large", "Plik jest za duży.", max_bytes=limit)
    client = await _client(request, sub)
    target = _target(policy, target_path)
    await ensure_space(client, content_length)
    content = await request.body()
    if len(content) != content_length:
        raise ProblemError("bad-request", "Długość treści nie zgadza się z Content-Length.")
    digest = hashlib.sha256(content).hexdigest()
    if expected_sha256 is not None and expected_sha256.lower() != digest:
        raise ProblemError(
            "validation-failed",
            "Skrót treści nie zgadza się z X-Content-Sha256.",
            errors=[{"pointer": "/X-Content-Sha256", "detail": "inny skrót SHA-256"}],
        )
    await scan_content(request, content, sub=str(sub), channel="service")
    await _ensure_folders(client, paths.parent(target))
    target = await _free_name(client, target, conflict)
    await client.upload(target, content)
    entry = await client.info(target)
    return ServiceWritten(
        file_id=entry.file_id,
        path=entry.path,
        etag=entry.etag,
        size_bytes=entry.size,
        sha256=digest,
    )


@router.get("/users/{sub}/files/{file_id}", openapi_extra=CLIENTS_EXTRA)
async def service_metadata(
    request: Request, caller: Service, sub: uuid.UUID, file_id: int
) -> ServiceFile:
    policy = _policy(caller, "metadata")
    client = await _client(request, sub)
    return await _describe(client, policy, await _owned(client, policy, file_id))


@router.get(
    "/users/{sub}/files/{file_id}/content",
    response_class=StreamingResponse,
    openapi_extra=CLIENTS_EXTRA,
)
async def service_read(
    request: Request,
    caller: Service,
    sub: uuid.UUID,
    file_id: int,
    range_header: Annotated[str | None, Header(alias="Range")] = None,
) -> StreamingResponse:
    policy = _policy(caller, "read")
    client = await _client(request, sub)
    entry = await _owned(client, policy, file_id)
    if entry.is_folder:
        raise ProblemError("not-found", "Nie ma takiego pliku.")
    opened = await client.download(entry.path, byte_range=range_header)
    return StreamingResponse(
        opened.body,
        status_code=opened.status,
        headers=opened.headers,
        background=BackgroundTask(opened.response.aclose),
    )


@router.get("/users/{sub}/files", openapi_extra=CLIENTS_EXTRA)
async def service_list(
    request: Request,
    caller: Service,
    sub: uuid.UUID,
    parent_id: int,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> ServicePage:
    policy = _policy(caller, "list")
    client = await _client(request, sub)
    folder = await _owned(client, policy, parent_id)
    if not folder.is_folder:
        raise ProblemError("not-found", "Nie ma takiego folderu.")
    entries = await client.list_folder(folder.path)
    start = decode_cursor(cursor)
    chosen = entries[start : start + limit]
    items = [await _describe(client, policy, entry) for entry in chosen]
    more = start + limit < len(entries)
    return ServicePage(items=items, next_cursor=encode_cursor(start + limit) if more else None)


@router.post("/users/{sub}/folders", status_code=201, openapi_extra=CLIENTS_EXTRA)
async def service_folder(
    request: Request,
    response: Response,
    caller: Service,
    sub: uuid.UUID,
    body: ServiceFolderRequest,
) -> ServiceFile:
    policy = _policy(caller, "folders")
    client = await _client(request, sub)
    target = _target(policy, body.path)
    try:
        existing = await client.info(target)
    except ProblemError as error:
        if error.code != "not-found":
            raise
        await _ensure_folders(client, target)
        existing = await client.info(target)
    else:
        if not existing.is_folder:
            raise ProblemError("conflict", "Pod tą ścieżką leży plik.", conflict="state")
        response.status_code = 200
    return await _describe(client, policy, existing)


@router.get("/users/{sub}/quota", openapi_extra=CLIENTS_EXTRA)
async def service_quota(request: Request, caller: Service, sub: uuid.UUID) -> Quota:
    _policy(caller, "quota")
    return await current_usage(request, str(sub))


@router.delete("/users/{sub}/files/{file_id}", status_code=204, openapi_extra=CLIENTS_EXTRA)
async def service_delete(
    request: Request,
    caller: Service,
    sub: uuid.UUID,
    file_id: int,
    mode: Literal["trash", "permanent"] = "trash",
) -> Response:
    policy = _policy(caller, "delete_permanent" if mode == "permanent" else "delete_trash")
    client = await _client(request, sub)
    entry = await _owned(client, policy, file_id)
    runtime: Runtime = request.app.state.runtime
    async with runtime.sessions() as session, session.begin():
        await audit.record(
            session,
            audit.AuditEntry(
                action="file.deleted_permanently" if mode == "permanent" else "file.trashed",
                subject_sub=str(sub),
                actor_id=caller.client_id,
                actor_type="system",
                target_type="file",
                target_id=str(entry.file_id),
                details={"mode": mode, "client_id": caller.client_id},
                auth_context=audit.auth_context_of(caller),
                request_id=audit.request_id_of(request),
            ),
        )
        await client.delete(entry.path)
        if mode == "permanent":
            removed = [
                item for item in await client.trash_items() if item.original_path == entry.path
            ]
            if removed:
                newest = max(removed, key=lambda item: item.deleted_at)
                await publish_purged(request, session, str(sub), [newest])
                await client.purge(newest.item_id)
    return Response(status_code=204)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
