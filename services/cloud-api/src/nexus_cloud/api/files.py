# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/files.py
# Responsibility:   Implements files.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Trasy plików i folderów dysku konta (``/api/cloud/v1/files*``, ``/api/cloud/v1/folders``).

Każda trasa działa na koncie Nextcloud konta z tokenu (uid = ``sub``). Zapis jednym żądaniem
przyjmuje najwyżej ``MAX_SINGLE_UPLOAD`` bajtów i przechodzi skan ClamAV przed zapisem; większe
pliki idą przesyłaniem kawałkami (``/uploads``).
"""

import base64
import re
from datetime import datetime
from typing import Annotated, Final
from urllib.parse import quote

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import StreamingResponse
from nexus_api_contracts.events import uuid7
from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.tokens import TokenClaims
from nexus_events.envelope import build_event
from pydantic import BaseModel, Field
from sqlalchemy import text
from starlette.background import BackgroundTask

from nexus_cloud import audit, auth
from nexus_cloud.files import paths
from nexus_cloud.nextcloud.webdav import DavClient, Entry
from nexus_cloud.runtime import Runtime
from nexus_cloud.scanning import clamd

router = APIRouter()

#: Zapis jednym żądaniem przyjmuje najwyżej tyle bajtów (tyle samo co jeden kawałek przesyłania).
MAX_SINGLE_UPLOAD: Final = 100 * 1024 * 1024

#: Strona listy folderu ma domyślnie tyle pozycji.
DEFAULT_LIMIT: Final = 100

#: Strona listy folderu ma najwyżej tyle pozycji.
MAX_LIMIT: Final = 500

#: Usunięcie jednym żądaniem obejmuje najwyżej tyle ścieżek.
MAX_DELETE: Final = 1000

#: Identyfikator wersji pliku jest znacznikiem czasu Nextclouda złożonym z cyfr.
VERSION_ID: Final = re.compile(r"^[0-9]{1,20}$")

Reader = Annotated[TokenClaims, Depends(auth.require_scope(auth.READ_SCOPE))]
Writer = Annotated[TokenClaims, Depends(auth.require_scope(auth.WRITE_SCOPE))]


class FileItem(BaseModel):
    """Model opisuje plik albo folder dysku."""

    file_id: int
    path: str
    name: str
    type: str = Field(description="file albo folder")
    mime: str
    size_bytes: int
    etag: str
    modified_at: datetime
    favorite: bool


class FilePage(BaseModel):
    """Model zawiera stronę zawartości folderu i kursor następnej strony."""

    items: list[FileItem]
    next_cursor: str | None


class FolderRequest(BaseModel):
    path: str = Field(min_length=1)


class MoveRequest(BaseModel):
    path: str = Field(min_length=1)
    new_path: str = Field(min_length=1)
    overwrite: bool = False


class CopyRequest(BaseModel):
    path: str = Field(min_length=1)
    new_path: str = Field(min_length=1)


class DeleteRequest(BaseModel):
    paths: list[str] = Field(min_length=1, max_length=MAX_DELETE)


class DeleteResult(BaseModel):
    """Model zawiera ścieżki przeniesione do kosza."""

    deleted: list[str]


class Written(BaseModel):
    """Model opisuje plik po zapisie."""

    file_id: int
    path: str
    etag: str
    size_bytes: int


def file_item(entry: Entry) -> FileItem:
    """Funkcja zamienia element WebDAV na opis pliku albo folderu w odpowiedzi API."""
    return FileItem(
        file_id=entry.file_id,
        path=entry.path,
        name=entry.name,
        type="folder" if entry.is_folder else "file",
        mime=entry.mime,
        size_bytes=entry.size,
        etag=entry.etag,
        modified_at=entry.modified,
        favorite=entry.favorite,
    )


async def client_for(request: Request, caller: TokenClaims) -> DavClient:
    """Funkcja zwraca klienta WebDAV dysku konta z tokenu."""
    runtime: Runtime = request.app.state.runtime
    return await runtime.files(caller.sub)


async def ensure_space(client: DavClient, needed: int, replaced: int = 0) -> None:
    """Funkcja odrzuca zapis ``needed`` bajtów, który przekroczyłby kwotę konta; ``replaced``
    to rozmiar nadpisywanego pliku."""
    space = await client.space()
    if space.available_bytes is not None and needed - replaced > space.available_bytes:
        raise ProblemError(
            "plan-limit-exceeded",
            "Przestrzeń konta jest pełna. Usuń niepotrzebne pliki albo opróżnij kosz, aby "
            "przesłać nowe.",
            limit_name="storage.bytes",
            limit=space.used_bytes + space.available_bytes,
        )


def encode_cursor(offset: int) -> str:
    """Funkcja zapisuje przesunięcie strony jako kursor base64url."""
    return base64.urlsafe_b64encode(str(offset).encode()).decode().rstrip("=")


def decode_cursor(cursor: str | None) -> int:
    """Funkcja odczytuje przesunięcie strony z kursora; brak kursora oznacza początek."""
    if not cursor:
        return 0
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        return max(0, int(base64.urlsafe_b64decode(padded).decode()))
    except (ValueError, UnicodeDecodeError) as error:
        raise ProblemError("bad-request", "Niepoprawny kursor strony.") from error


@router.get("/files")
async def list_folder(
    request: Request,
    caller: Reader,
    path: str = "/",
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> FilePage:
    client = await client_for(request, caller)
    folder = paths.normalize(path)
    entries = await client.list_folder(folder)
    start = decode_cursor(cursor)
    page = entries[start : start + limit]
    following = start + limit
    return FilePage(
        items=[file_item(entry) for entry in page],
        next_cursor=encode_cursor(following) if following < len(entries) else None,
    )


@router.get("/files/info")
async def file_info(
    request: Request,
    caller: Reader,
    path: str | None = None,
    file_id: Annotated[int | None, Query(ge=1)] = None,
) -> FileItem:
    client = await client_for(request, caller)
    if file_id is not None:
        return file_item(await client.by_id(file_id))
    if path is None:
        raise ProblemError("bad-request", "Podaj path albo file_id.")
    return file_item(await client.info(paths.normalize(path)))


#: Przeglądarka wyświetla na miejscu tylko typy z tej listy; pozostałe typy są zawsze pobierane.
INLINE_TYPES: Final = ("image/", "video/", "audio/", "text/plain", "application/pdf")

#: Typy z tej listy mogą uruchamiać skrypty, więc nigdy nie są wyświetlane na miejscu.
NEVER_INLINE: Final = ("image/svg+xml",)


def _displayable(content_type: str) -> bool:
    mime = content_type.split(";", 1)[0].strip().lower()
    return mime.startswith(INLINE_TYPES) and mime not in NEVER_INLINE


def _disposition(name: str, inline: bool) -> str:
    kind = "inline" if inline else "attachment"
    return f"{kind}; filename*=UTF-8''{quote(name)}"


@router.get("/files/content", response_class=StreamingResponse)
async def download(
    request: Request,
    caller: Reader,
    path: str,
    inline: bool = False,
    version: str | None = None,
    range_header: Annotated[str | None, Header(alias="Range")] = None,
) -> StreamingResponse:
    client = await client_for(request, caller)
    target = paths.item(path)
    source: str | None = None
    if version is not None:
        if not VERSION_ID.match(version):
            raise ProblemError("not-found", "Nie ma takiej wersji pliku.")
        source = client.version_url((await client.info(target)).file_id, version)
    opened = await client.download(target, byte_range=range_header, url=source)
    shown = inline and _displayable(opened.headers.get("content-type", ""))
    headers = {
        **opened.headers,
        "Content-Disposition": _disposition(paths.name(target), shown),
        "X-Content-Type-Options": "nosniff",
        # Treść konta otwarta w przeglądarce nie uruchamia skryptów ani nie wczytuje zasobów.
        "Content-Security-Policy": "default-src 'none'; img-src 'self'; media-src 'self'; sandbox",
    }
    return StreamingResponse(
        opened.body,
        status_code=opened.status,
        headers=headers,
        background=BackgroundTask(opened.response.aclose),
    )


_INCIDENT: Final = text(
    "INSERT INTO app.scan_incidents (id, user_id, channel, signature, action) "
    "VALUES (:id, :sub, :channel, :signature, 'rejected')"
)


async def _record_incident(request: Request, sub: str, channel: str, signature: str) -> None:
    """Funkcja zapisuje wykrycie w ``scan_incidents`` i publikuje ``cloud.file.quarantined``."""
    runtime: Runtime = request.app.state.runtime
    incident = uuid7()
    envelope = build_event(
        "cloud.file.quarantined",
        source="nexus-cloud/api",
        subject=sub,
        data={"object_id": incident, "signature": signature, "file_id": None, "channel": channel},
        request_id=audit.request_id_of(request),
    )
    async with runtime.sessions() as session, session.begin():
        await session.execute(
            _INCIDENT, {"id": incident, "sub": sub, "channel": channel, "signature": signature}
        )
        await runtime.outbox.add(session, envelope)


async def scan_content(request: Request, content: bytes, *, sub: str, channel: str = "api") -> None:
    """Funkcja odrzuca treść ze złośliwym oprogramowaniem, zapisuje wykrycie konta ``sub`` i zgłasza
    niedostępność skanera."""
    runtime: Runtime = request.app.state.runtime
    try:
        signature = await clamd.scan(runtime.settings.clamd_socket, content)
    except clamd.ScanUnavailable as error:
        raise ProblemError(
            "service-unavailable",
            "Skaner antywirusowy jest chwilowo niedostępny. Spróbuj ponownie za chwilę.",
            dependency="clamd",
            retry_after_seconds=30,
        ) from error
    if signature is not None:
        await _record_incident(request, sub, channel, signature)
        raise ProblemError(
            "validation-failed",
            "Plik zawiera złośliwe oprogramowanie i nie został zapisany.",
            errors=[{"pointer": "/content", "detail": f"wykryto: {signature}"}],
        )


@router.put("/files/content", status_code=201)
async def upload(
    request: Request,
    response: Response,
    caller: Writer,
    path: str,
    if_match: Annotated[str | None, Header(alias="If-Match")] = None,
    content_length: Annotated[int | None, Header(alias="Content-Length")] = None,
) -> Written:
    if content_length is not None and content_length > MAX_SINGLE_UPLOAD:
        raise ProblemError(
            "payload-too-large",
            "Plik jest za duży na zapis jednym żądaniem; użyj przesyłania kawałkami.",
            max_bytes=MAX_SINGLE_UPLOAD,
        )
    target = paths.item(path)
    content = await request.body()
    if len(content) > MAX_SINGLE_UPLOAD:
        raise ProblemError(
            "payload-too-large",
            "Plik jest za duży na zapis jednym żądaniem; użyj przesyłania kawałkami.",
            max_bytes=MAX_SINGLE_UPLOAD,
        )
    await scan_content(request, content, sub=caller.sub)
    client = await client_for(request, caller)
    existing: Entry | None = None
    try:
        existing = await client.info(target)
    except ProblemError as error:
        if error.code != "not-found":
            raise
    await ensure_space(client, len(content), existing.size if existing else 0)
    await client.upload(target, content, if_match=if_match)
    entry = await client.info(target)
    if existing is not None:
        response.status_code = 200
    return Written(file_id=entry.file_id, path=entry.path, etag=entry.etag, size_bytes=entry.size)


@router.post("/folders", status_code=201)
async def make_folder(request: Request, caller: Writer, body: FolderRequest) -> FileItem:
    client = await client_for(request, caller)
    target = paths.item(body.path)
    await client.make_folder(target)
    return file_item(await client.info(target))


@router.patch("/files")
async def move(request: Request, caller: Writer, body: MoveRequest) -> FileItem:
    client = await client_for(request, caller)
    source, target = paths.item(body.path), paths.item(body.new_path)
    if target == source or target.startswith(source + "/"):
        raise ProblemError("bad-request", "Folderu nie można przenieść do niego samego.")
    await client.move(source, target, overwrite=body.overwrite)
    return file_item(await client.info(target))


@router.post("/files/copy", status_code=201)
async def copy(request: Request, caller: Writer, body: CopyRequest) -> FileItem:
    client = await client_for(request, caller)
    source, target = paths.item(body.path), paths.item(body.new_path)
    if target == source or target.startswith(source + "/"):
        raise ProblemError("bad-request", "Folderu nie można skopiować do niego samego.")
    await ensure_space(client, (await client.info(source)).size)
    await client.copy(source, target)
    return file_item(await client.info(target))


@router.post("/files/delete")
async def delete(request: Request, caller: Writer, body: DeleteRequest) -> DeleteResult:
    client = await client_for(request, caller)
    targets = list(dict.fromkeys(paths.item(path) for path in body.paths))
    for target in targets:
        await client.delete(target)
    return DeleteResult(deleted=targets)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
