# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/thumbnails.py
# Responsibility:   Implements the file thumbnail route of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Miniatury plików (``GET /api/cloud/v1/files/thumbnail?file_id=&size=``).

Miniaturę tworzy podgląd Nextclouda (``index.php/core/preview``) w kwadracie ``size`` pikseli
z zachowaniem proporcji. Plik bez podglądu (typ nieobsługiwany przez Nextcloud) daje 404.
Odpowiedź ma nagłówki ``nosniff`` i ``sandbox`` i jest przechowywana w pamięci prywatnej
przeglądarki najwyżej godzinę.
"""

from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse
from nexus_api_contracts.problems import ProblemError
from starlette.background import BackgroundTask

from nexus_cloud.api.files import Reader, client_for

router = APIRouter()


@router.get("/files/thumbnail", response_class=StreamingResponse)
async def thumbnail(
    request: Request,
    caller: Reader,
    file_id: Annotated[int, Query(ge=1)],
    size: Annotated[int, Query(ge=64, le=1024)] = 256,
) -> StreamingResponse:
    client = await client_for(request, caller)
    entry = await client.by_id(file_id)
    if entry.is_folder:
        raise ProblemError("not-found", "Nie ma takiego pliku.")
    opened = await client.download(entry.path, url=client.preview_url(file_id, size))
    content_type = opened.headers.get("content-type", "")
    if not content_type.startswith(("image/png", "image/jpeg", "image/webp", "image/gif")):
        await opened.response.aclose()
        raise ProblemError("not-found", "Plik nie ma miniatury.")
    headers = {
        "Content-Type": content_type,
        "Cache-Control": "private, max-age=3600",
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "default-src 'none'; sandbox",
    }
    if "content-length" in opened.headers:
        headers["Content-Length"] = opened.headers["content-length"]
    return StreamingResponse(
        opened.body,
        status_code=200,
        headers=headers,
        background=BackgroundTask(opened.response.aclose),
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
