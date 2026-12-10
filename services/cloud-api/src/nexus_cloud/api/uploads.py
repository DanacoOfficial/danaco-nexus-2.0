# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/uploads.py
# Responsibility:   Implements the chunked upload routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Trasy przesyłania kawałkami (``/api/cloud/v1/uploads``) nad Nextcloud chunking v2.

Start sesji sprawdza rozmiar pliku i wolne miejsce konta, kawałki przechodzą skan ClamAV przed
zapisem, a złożenie sprawdza komplet kawałków. Stan przyjętych kawałków pochodzi z folderu
przesyłania Nextclouda, więc przerwane przesyłanie można wznowić od brakujących kawałków.
"""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Final

from fastapi import APIRouter, Header, Path, Request, Response
from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.tokens import TokenClaims
from pydantic import BaseModel, Field

from nexus_cloud.api.files import Writer, Written, client_for, ensure_space, scan_content
from nexus_cloud.files import paths
from nexus_cloud.files.uploads import UploadSession
from nexus_cloud.runtime import Runtime

router = APIRouter()

MIB: Final = 1024 * 1024

#: Kawałek ma najmniej tyle bajtów (wymóg Nextcloud chunking v2 dla każdego kawałka poza
#: ostatnim).
MIN_CHUNK: Final = 5 * MIB

#: Kawałek ma najwyżej tyle bajtów.
MAX_CHUNK: Final = 100 * MIB

#: Start sesji bez ``chunk_size`` przyjmuje taki rozmiar kawałka.
DEFAULT_CHUNK: Final = 10 * MIB

#: Nextcloud chunking v2 przyjmuje najwyżej tyle kawałków jednego pliku.
MAX_CHUNKS: Final = 10_000

#: Plik przesyłany kawałkami ma najwyżej tyle bajtów.
MAX_FILE_BYTES: Final = MAX_CHUNKS * MAX_CHUNK


class UploadRequest(BaseModel):
    path: str = Field(min_length=1)
    size: int = Field(ge=0)
    chunk_size: int | None = Field(default=None, ge=MIN_CHUNK, le=MAX_CHUNK)


class CompleteRequest(BaseModel):
    size: int = Field(ge=0)
    mtime: int | None = Field(default=None, ge=0, description="czas modyfikacji, sekundy Unix")


class UploadState(BaseModel):
    """Model opisuje sesję przesyłania i przyjęte kawałki."""

    upload_id: uuid.UUID
    path: str
    size_bytes: int
    chunk_size: int
    chunk_count: int
    received: list[int]
    expires_at: datetime


def _state(session: UploadSession, received: list[int]) -> UploadState:
    return UploadState(
        upload_id=session.upload_id,
        path=session.path,
        size_bytes=session.size_bytes,
        chunk_size=session.chunk_size,
        chunk_count=session.chunk_count,
        received=received,
        expires_at=session.expires_at,
    )


def _runtime(request: Request) -> Runtime:
    runtime: Runtime = request.app.state.runtime
    return runtime


async def _session(request: Request, caller: TokenClaims, upload_id: uuid.UUID) -> UploadSession:
    found = await _runtime(request).uploads.get(caller.sub, upload_id)
    if found is None:
        raise ProblemError("not-found", "Nie ma takiej sesji przesyłania.")
    if found.expired(datetime.now(UTC)):
        raise ProblemError(
            "conflict",
            "Sesja przesyłania wygasła; rozpocznij przesyłanie od nowa.",
            conflict="state",
        )
    return found


@router.post("/uploads", status_code=201)
async def start(request: Request, caller: Writer, body: UploadRequest) -> UploadState:
    if body.size > MAX_FILE_BYTES:
        raise ProblemError(
            "payload-too-large",
            "Plik przekracza największy dozwolony rozmiar.",
            max_bytes=MAX_FILE_BYTES,
        )
    chunk_size = body.chunk_size or DEFAULT_CHUNK
    if -(-body.size // chunk_size) > MAX_CHUNKS:
        raise ProblemError(
            "validation-failed",
            "Plik ma za dużo kawałków; wybierz większy rozmiar kawałka.",
            errors=[{"pointer": "/chunk_size", "detail": f"najwyżej {MAX_CHUNKS} kawałków"}],
        )
    target = paths.item(body.path)
    client = await client_for(request, caller)
    await ensure_space(client, body.size)
    store = _runtime(request).uploads
    now = datetime.now(UTC)
    for expired in await store.remove_expired(caller.sub, now):
        await client.cancel_upload(str(expired))
    session = await store.create(caller.sub, target, body.size, chunk_size, now)
    try:
        await client.start_upload(str(session.upload_id), target)
    except ProblemError:
        await store.delete(session.upload_id)
        raise
    return _state(session, [])


@router.get("/uploads/{upload_id}")
async def state(request: Request, caller: Writer, upload_id: uuid.UUID) -> UploadState:
    session = await _session(request, caller, upload_id)
    client = await client_for(request, caller)
    received = await client.chunks(str(upload_id), session.path)
    return _state(session, sorted(received))


@router.put("/uploads/{upload_id}/chunks/{number}", status_code=204)
async def put_chunk(
    request: Request,
    caller: Writer,
    upload_id: uuid.UUID,
    number: Annotated[int, Path(ge=1)],
    content_length: Annotated[int | None, Header(alias="Content-Length")] = None,
) -> Response:
    session = await _session(request, caller, upload_id)
    if number > session.chunk_count:
        raise ProblemError("bad-request", f"Sesja ma {session.chunk_count} kawałków.")
    expected = session.expected_size(number)
    if content_length is None:
        raise ProblemError("bad-request", "Kawałek wymaga nagłówka Content-Length.")
    if content_length > MAX_CHUNK:
        raise ProblemError("payload-too-large", "Kawałek jest za duży.", max_bytes=MAX_CHUNK)
    content = await request.body()
    if len(content) != expected:
        raise ProblemError(
            "validation-failed",
            "Rozmiar kawałka nie zgadza się z sesją przesyłania.",
            errors=[{"pointer": "/content", "detail": f"oczekiwano {expected} bajtów"}],
        )
    await scan_content(request, content, sub=caller.sub)
    client = await client_for(request, caller)
    await client.put_chunk(str(upload_id), number, content, session.path, session.size_bytes)
    return Response(status_code=204)


@router.post("/uploads/{upload_id}/complete", status_code=201)
async def complete(
    request: Request, caller: Writer, upload_id: uuid.UUID, body: CompleteRequest
) -> Written:
    session = await _session(request, caller, upload_id)
    if body.size != session.size_bytes:
        raise ProblemError(
            "validation-failed",
            "Rozmiar pliku nie zgadza się z sesją przesyłania.",
            errors=[{"pointer": "/size", "detail": f"oczekiwano {session.size_bytes}"}],
        )
    client = await client_for(request, caller)
    received = await client.chunks(str(upload_id), session.path)
    missing = [
        number
        for number in range(1, session.chunk_count + 1)
        if received.get(number) != session.expected_size(number)
    ]
    if missing:
        raise ProblemError(
            "conflict",
            f"Brakuje kawałków: {', '.join(map(str, missing[:20]))}.",
            conflict="state",
        )
    await client.finish_upload(str(upload_id), session.path, session.size_bytes, body.mtime)
    await _runtime(request).uploads.delete(upload_id)
    entry = await client.info(session.path)
    return Written(file_id=entry.file_id, path=entry.path, etag=entry.etag, size_bytes=entry.size)


@router.delete("/uploads/{upload_id}", status_code=204)
async def cancel(request: Request, caller: Writer, upload_id: uuid.UUID) -> Response:
    found = await _runtime(request).uploads.get(caller.sub, upload_id)
    if found is None:
        raise ProblemError("not-found", "Nie ma takiej sesji przesyłania.")
    client = await client_for(request, caller)
    await client.cancel_upload(str(upload_id))
    await _runtime(request).uploads.delete(upload_id)
    return Response(status_code=204)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
