# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/favorites.py
# Responsibility:   Implements the favorites and name search routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Trasy ulubionych (``/api/cloud/v1/favorites``) i wyszukiwania po nazwie (``/search``).

Ulubione to właściwość ``oc:favorite`` elementu w Nextcloudzie. Wyszukiwanie i odczyt po
``file_id`` korzystają z zapytania DAV ``SEARCH`` ograniczonego do konta, więc identyfikatory
innych kont dają ``not-found``.
"""

from typing import Annotated, Final

from fastapi import APIRouter, Path, Query, Request, Response

from nexus_cloud.api.files import (
    FileItem,
    FilePage,
    Reader,
    Writer,
    client_for,
    decode_cursor,
    encode_cursor,
    file_item,
)

router = APIRouter()

#: Wyszukiwanie zwraca najwyżej tyle pozycji łącznie ze wszystkimi stronami.
MAX_RESULTS: Final = 1000

#: Strona wyników ma domyślnie tyle pozycji.
DEFAULT_LIMIT: Final = 50

#: Strona wyników ma najwyżej tyle pozycji.
MAX_LIMIT: Final = 200

FileId = Annotated[int, Path(ge=1)]


@router.get("/favorites")
async def list_favorites(request: Request, caller: Reader) -> list[FileItem]:
    client = await client_for(request, caller)
    return [file_item(entry) for entry in await client.favorites()]


@router.put("/favorites/{file_id}", status_code=204)
async def add_favorite(request: Request, caller: Writer, file_id: FileId) -> Response:
    client = await client_for(request, caller)
    entry = await client.by_id(file_id)
    await client.set_favorite(entry.path, True)
    return Response(status_code=204)


@router.delete("/favorites/{file_id}", status_code=204)
async def remove_favorite(request: Request, caller: Writer, file_id: FileId) -> Response:
    client = await client_for(request, caller)
    entry = await client.by_id(file_id)
    await client.set_favorite(entry.path, False)
    return Response(status_code=204)


@router.get("/search")
async def search(
    request: Request,
    caller: Reader,
    q: Annotated[str, Query(min_length=1, max_length=200)],
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> FilePage:
    client = await client_for(request, caller)
    start = decode_cursor(cursor)
    found = await client.search(q.strip(), min(MAX_RESULTS, start + limit + 1))
    following = start + limit
    return FilePage(
        items=[file_item(entry) for entry in found[start:following]],
        next_cursor=encode_cursor(following) if len(found) > following else None,
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
