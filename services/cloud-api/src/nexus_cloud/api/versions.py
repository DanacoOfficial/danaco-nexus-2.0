# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/versions.py
# Responsibility:   Implements the file version routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Trasy wersji plików (``/api/cloud/v1/files/versions``) nad wersjami Nextclouda.

Nextcloud zachowuje poprzednią treść pliku przy każdym nadpisaniu. Lista zwraca wersje od
najnowszej, pobranie wersji obsługuje ``GET /files/content?version=``, a przywrócenie zamienia
bieżącą treść z wybraną wersją po kontroli wolnego miejsca konta. Dostępność według uprawnienia
``cloud.versions`` zależy od trasy uprawnień ``nexus-billing`` i nie jest jeszcze sprawdzana.
"""

from datetime import datetime

from fastapi import APIRouter, Request
from nexus_api_contracts.problems import ProblemError
from pydantic import BaseModel, Field

from nexus_cloud.api.files import (
    VERSION_ID,
    FileItem,
    Reader,
    Writer,
    client_for,
    ensure_space,
    file_item,
)
from nexus_cloud.files import paths

router = APIRouter()


class VersionItem(BaseModel):
    """Model opisuje poprzednią wersję pliku."""

    version_id: str
    size_bytes: int
    modified_at: datetime


class RestoreVersionRequest(BaseModel):
    path: str = Field(min_length=1)


@router.get("/files/versions")
async def list_versions(request: Request, caller: Reader, path: str) -> list[VersionItem]:
    client = await client_for(request, caller)
    entry = await client.info(paths.item(path))
    if entry.is_folder:
        raise ProblemError("bad-request", "Folder nie ma wersji.")
    return [
        VersionItem(
            version_id=version.version_id,
            size_bytes=version.size,
            modified_at=version.modified,
        )
        for version in await client.versions(entry.file_id)
    ]


@router.post("/files/versions/{version_id}/restore")
async def restore_version(
    request: Request, caller: Writer, version_id: str, body: RestoreVersionRequest
) -> FileItem:
    if not VERSION_ID.match(version_id):
        raise ProblemError("not-found", "Nie ma takiej wersji pliku.")
    client = await client_for(request, caller)
    target = paths.item(body.path)
    entry = await client.info(target)
    if entry.is_folder:
        raise ProblemError("bad-request", "Folder nie ma wersji.")
    chosen = next(
        (item for item in await client.versions(entry.file_id) if item.version_id == version_id),
        None,
    )
    if chosen is None:
        raise ProblemError("not-found", "Nie ma takiej wersji pliku.")
    await ensure_space(client, chosen.size, entry.size)
    await client.restore_version(entry.file_id, version_id)
    return file_item(await client.info(target))


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
