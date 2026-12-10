# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/internal/search_documents.py
# Responsibility:   Exposes account files as SearchDocument records for the search indexer.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Dokumenty dla indeksu Search (``/api/cloud/v1/internal/search-documents``).

Klient ``nexus-search-service`` (zakres ``nexus.cloud.internal``) czyta pojedynczy
``SearchDocument`` pliku albo folderu i listę dokumentów konta (``fileid`` rosnąco, najwyżej
``MAX_LIMIT`` na stronę, opcjonalnie gałąź ``path_prefix``). Dla plików z listy ekstrakcji
(PDF, DOCX, ODT, XLSX, HTML, tekst) do 10 MB dokument ma ``content_url``: adres trasy treści na
porcie wewnętrznym z ``etag`` pliku, podpisany HMAC-SHA256 nad (``file_id``, ``user_id``, ``etag``, ``exp``,
``nonce``), ważny ``CONTENT_URL_SECONDS`` sekund i jednorazowy (klucz ``nonce`` w Valkey). Bez
klucza podpisu z pliku ``DANACO_NEXUS_2_CLOUD_CONTENT_URL_KEY_FILE`` dokumenty nie mają
``content_url``, a trasa treści odpowiada 404. Konto spoza ``cloud_accounts`` daje 404 i nie
jest zakładane. Udziały typu link nie trafiają do ``acl``.
"""

import hashlib
import hmac
import secrets
import time
import uuid
from typing import Annotated, Any, Final
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.tokens import TokenClaims
from sqlalchemy import text
from starlette.background import BackgroundTask

from nexus_cloud import auth
from nexus_cloud.api.files import decode_cursor, encode_cursor
from nexus_cloud.files import paths
from nexus_cloud.nextcloud.webdav import DavClient, Entry
from nexus_cloud.runtime import Runtime

CLIENT: Final = "nexus-search-service"
MAX_LIMIT: Final = 500
DEFAULT_LIMIT: Final = 100
CONTENT_URL_SECONDS: Final = 300
EXTRACT_MAX_BYTES: Final = 10 * 1024 * 1024
EXTRACT_TYPES: Final = frozenset(
    {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.oasis.opendocument.text",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "text/html",
    }
)

_dependency, CLIENTS_EXTRA = auth.internal_client([CLIENT])
Indexer = Annotated[TokenClaims, Depends(_dependency)]
_KNOWN: Final = text("SELECT 1 FROM app.cloud_accounts WHERE sub = :sub")

router = APIRouter()


def _extractable(entry: Entry) -> bool:
    mime = entry.mime.split(";", 1)[0].strip().lower()
    return (mime in EXTRACT_TYPES or mime.startswith("text/")) and entry.size <= EXTRACT_MAX_BYTES


def signature(key: bytes, file_id: int, user_id: str, etag: str, expires: int, nonce: str) -> str:
    """Funkcja zwraca podpis HMAC-SHA256 adresu treści w zapisie szesnastkowym."""
    message = f"{file_id}\n{user_id}\n{etag}\n{expires}\n{nonce}".encode()
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def _content_url(request: Request, entry: Entry, user_id: str) -> str | None:
    runtime: Runtime = request.app.state.runtime
    key = runtime.settings.content_url_key
    if key is None or entry.is_folder or not _extractable(entry):
        return None
    expires = int(time.time()) + CONTENT_URL_SECONDS
    nonce = secrets.token_urlsafe(16)
    query = urlencode(
        {
            "user_id": user_id,
            "etag": entry.etag,
            "exp": expires,
            "nonce": nonce,
            "sig": signature(key, entry.file_id, user_id, entry.etag, expires, nonce),
        }
    )
    base = runtime.settings.internal_url
    return f"{base}/api/cloud/v1/internal/search-documents/{entry.file_id}/content?{query}"


def document(request: Request, entry: Entry, user_id: str) -> dict[str, Any]:
    """Funkcja zamienia element konta na ``SearchDocument`` (``schema_version`` 1)."""
    return {
        "schema_version": 1,
        "user_id": user_id,
        "source": "cloud",
        "source_id": str(entry.file_id),
        "kind": "folder" if entry.is_folder else "file",
        "title": entry.name[:500],
        "body_excerpt": "",
        "body_text": "",
        "people": [],
        "updated_at": entry.modified.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "deep_link": f"/cloud/files/{entry.file_id}",
        "acl": {"users": [], "orgs": [], "groups": []},
        "facets": {
            "mime": entry.mime,
            "path": entry.path,
            "size": entry.size,
            "node_type": "folder" if entry.is_folder else "file",
        },
        "content_url": _content_url(request, entry, user_id),
        "source_version": entry.etag,
        "sensitivity": "normal",
    }


async def _account(request: Request, user_id: uuid.UUID) -> DavClient:
    runtime: Runtime = request.app.state.runtime
    async with runtime.sessions() as session:
        known = (await session.execute(_KNOWN, {"sub": str(user_id)})).first() is not None
    if not known:
        raise ProblemError("not-found", "Nie ma takiego konta.")
    return await runtime.files(str(user_id))


async def _walk(client: DavClient, root: str) -> list[Entry]:
    found: list[Entry] = []
    pending = [root]
    while pending:
        for entry in await client.list_folder(pending.pop()):
            found.append(entry)
            if entry.is_folder:
                pending.append(entry.path)
    return found


@router.get("/search-documents/{file_id}", openapi_extra=CLIENTS_EXTRA)
async def search_document(
    request: Request, caller: Indexer, file_id: int, user_id: uuid.UUID
) -> dict[str, Any]:
    client = await _account(request, user_id)
    return document(request, await client.by_id(file_id), str(user_id))


@router.get("/search-documents", openapi_extra=CLIENTS_EXTRA)
async def search_documents(
    request: Request,
    caller: Indexer,
    user_id: uuid.UUID,
    path_prefix: str | None = None,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> dict[str, Any]:
    client = await _account(request, user_id)
    root = paths.normalize(path_prefix or "/")
    after = decode_cursor(cursor)
    entries = sorted(
        (entry for entry in await _walk(client, root) if entry.file_id > after),
        key=lambda entry: entry.file_id,
    )
    chosen = entries[:limit]
    more = len(entries) > limit
    return {
        "items": [document(request, entry, str(user_id)) for entry in chosen],
        "next_cursor": encode_cursor(chosen[-1].file_id) if more and chosen else None,
    }


@router.get(
    "/search-documents/{file_id}/content",
    response_class=StreamingResponse,
    openapi_extra=CLIENTS_EXTRA,
)
async def search_document_content(
    request: Request, file_id: int, user_id: uuid.UUID, etag: str, exp: int, nonce: str, sig: str
) -> StreamingResponse:
    runtime: Runtime = request.app.state.runtime
    key = runtime.settings.content_url_key
    if key is None:
        raise ProblemError("not-found", "Adresy treści nie są skonfigurowane.")
    expected = signature(key, file_id, str(user_id), etag, exp, nonce)
    if not hmac.compare_digest(expected, sig) or exp < int(time.time()):
        raise ProblemError(
            "forbidden", "Adres treści jest błędny albo wygasł.", reason="client_not_allowed"
        )
    client = await _account(request, user_id)
    entry = await client.by_id(file_id)
    if entry.etag != etag:
        raise ProblemError("conflict", "Plik zmienił się po wydaniu adresu.", conflict="state")
    used = f"nexus:cloud:content-nonce:{nonce}"
    if not await runtime.valkey.set(used, "1", nx=True, ex=CONTENT_URL_SECONDS):
        raise ProblemError(
            "forbidden", "Adres treści został już użyty.", reason="client_not_allowed"
        )
    opened = await client.download(entry.path)
    return StreamingResponse(
        opened.body,
        status_code=200,
        headers=opened.headers,
        background=BackgroundTask(opened.response.aclose),
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
