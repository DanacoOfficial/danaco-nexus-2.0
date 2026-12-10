# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/archive.py
# Responsibility:   Implements the ZIP archive download route of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pobranie zaznaczonych plików i folderów jako archiwum ZIP (``POST /api/cloud/v1/files/archive``).

Usługa najpierw zbiera pliki (foldery rekurencyjnie) i sprawdza limity: najwyżej
``ZIP_MAX_ITEMS`` plików i ``ZIP_MAX_BYTES`` bajtów łącznie. Archiwum powstaje strumieniowo bez
kompresji (``ZIP_STORED``, ZIP64), plik po pliku pobierany z WebDAV, więc pamięć usługi nie
zależy od rozmiaru archiwum. Nazwy w archiwum są ścieżkami względnymi wobec folderu nadrzędnego
zaznaczonego elementu.
"""

import zipfile
from collections.abc import AsyncIterator
from typing import Final
from urllib.parse import quote

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from nexus_api_contracts.problems import ProblemError
from pydantic import BaseModel, Field

from nexus_cloud.api.files import Reader, client_for
from nexus_cloud.files import paths
from nexus_cloud.nextcloud.webdav import DavClient, Entry

router = APIRouter()

ZIP_MAX_ITEMS: Final = 1000
ZIP_MAX_BYTES: Final = 2 * 1024**3
DEFAULT_NAME: Final = "pliki.zip"


class ArchiveRequest(BaseModel):
    paths: list[str] = Field(min_length=1, max_length=ZIP_MAX_ITEMS)


class _Sink:
    """Klasa zbiera bajty zapisane przez ``zipfile`` do wysłania w kolejnym kawałku odpowiedzi."""

    def __init__(self) -> None:
        self.parts: list[bytes] = []

    def write(self, data: bytes) -> int:
        self.parts.append(bytes(data))
        return len(data)

    def flush(self) -> None:
        return None

    def close(self) -> None:
        return None

    def drain(self) -> bytes:
        data = b"".join(self.parts)
        self.parts.clear()
        return data


async def _collect(client: DavClient, selected: list[str]) -> list[tuple[str, Entry]]:
    found: list[tuple[str, Entry]] = []
    total = 0
    for raw in selected:
        root = await client.info(paths.item(raw))
        base = paths.parent(root.path)
        pending = [root]
        while pending:
            entry = pending.pop()
            if entry.is_folder:
                pending.extend(await client.list_folder(entry.path))
                continue
            found.append((entry.path.removeprefix(base).lstrip("/"), entry))
            total += entry.size
            if len(found) > ZIP_MAX_ITEMS:
                raise ProblemError(
                    "validation-failed",
                    f"Archiwum może zawierać najwyżej {ZIP_MAX_ITEMS} plików.",
                    errors=[{"pointer": "/paths", "detail": "za dużo plików"}],
                )
            if total > ZIP_MAX_BYTES:
                raise ProblemError(
                    "payload-too-large",
                    "Zaznaczone pliki są za duże na jedno archiwum.",
                    max_bytes=ZIP_MAX_BYTES,
                )
    return sorted(found, key=lambda item: item[0])


async def _stream(client: DavClient, members: list[tuple[str, Entry]]) -> AsyncIterator[bytes]:
    sink = _Sink()
    with zipfile.ZipFile(sink, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, entry in members:
            opened = await client.download(entry.path)
            try:
                with archive.open(name, "w", force_zip64=True) as member:
                    async for chunk in opened.body:
                        member.write(chunk)
                        yield sink.drain()
            finally:
                await opened.response.aclose()
            yield sink.drain()
    yield sink.drain()


def _archive_name(selected: list[str]) -> str:
    if len(selected) == 1:
        name = paths.name(paths.item(selected[0]))
        if name:
            return f"{name}.zip"
    return DEFAULT_NAME


@router.post("/files/archive", response_class=StreamingResponse)
async def archive(request: Request, caller: Reader, body: ArchiveRequest) -> StreamingResponse:
    client = await client_for(request, caller)
    members = await _collect(client, body.paths)
    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(_archive_name(body.paths))}",
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
    }
    return StreamingResponse(
        _stream(client, members), media_type="application/zip", headers=headers
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
