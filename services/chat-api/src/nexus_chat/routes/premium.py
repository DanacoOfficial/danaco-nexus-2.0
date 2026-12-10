# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/routes/premium.py
# Responsibility:   Implements premium.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasa zdarzeń lejka Premium (`POST /api/chat/v1/premium-extension-events`).

Interfejs zgłasza pokazanie (`viewed`) i użycie (`activated`) punktu rozszerzenia z deklaracji
`premium-extensions.json`. Usługa publikuje `chat.premium_extension.viewed` albo
`chat.premium_extension.activated` przez `event_outbox`. Konto ma limit 60 żądań na minutę,
a pokazanie jednego punktu w jednej karcie jest publikowane raz.
"""

import json
from functools import cache
from pathlib import Path
from typing import Annotated, Final, Literal

from fastapi import APIRouter, Request, Response
from nexus_api_contracts.problems import ProblemError
from pydantic import BaseModel, Field

from nexus_chat.auth import Reader
from nexus_chat.request_context import current_request_id
from nexus_chat.runtime import Runtime
from nexus_chat.service import events

router = APIRouter()

REQUESTS_PER_MINUTE: Final = 60
WINDOW_SECONDS: Final = 60
VIEWED_MEMORY_SECONDS: Final = 24 * 3600
UUID_PATTERN: Final = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
_PACKAGE_DIR: Final = Path(__file__).resolve().parents[1]
_BUNDLED: Final = _PACKAGE_DIR / "data" / "premium-extensions.json"
_REPOSITORY: Final = (
    _PACKAGE_DIR.parents[3] / "contracts" / "schemas" / "chat" / "premium-extensions.json"
)


class PremiumExtensionEvent(BaseModel):
    extension_id: str = Field(min_length=1, max_length=120)
    kind: Literal["viewed", "activated"]
    surface: Literal["web", "pwa", "desktop", "mobile", "one_webui"]
    session_id: Annotated[str, Field(pattern=UUID_PATTERN)]


@cache
def extension_ids() -> frozenset[str]:
    """Funkcja zwraca identyfikatory punktów z deklaracji; zbudowany pakiet niesie kopię pliku
    w katalogu `data/`, a drzewo źródłowe czyta plik z `contracts/schemas/chat/`."""
    path = _BUNDLED if _BUNDLED.is_file() else _REPOSITORY
    document = json.loads(path.read_text(encoding="utf-8"))
    return frozenset(item["id"] for item in document["extensions"])


async def _check_rate(runtime: Runtime, sub: str) -> None:
    key = f"chat:rl:{sub}:premium-events"
    count = await runtime.cache.incr(key)
    if count == 1:
        await runtime.cache.expire(key, WINDOW_SECONDS)
    if count > REQUESTS_PER_MINUTE:
        remaining = await runtime.cache.ttl(key)
        raise ProblemError(
            "too-many-requests",
            "Zbyt wiele zdarzeń punktów rozszerzeń w ciągu minuty.",
            limit_scope="account",
            retry_after_seconds=max(int(remaining), 1),
        )


@router.post("/premium-extension-events", status_code=202)
async def record_premium_extension_event(
    request: Request, caller: Reader, body: PremiumExtensionEvent
) -> Response:
    runtime: Runtime = request.app.state.runtime
    if body.extension_id not in extension_ids():
        raise ProblemError(
            "validation-failed",
            "Punkt rozszerzenia nie należy do deklaracji Nexus Chat.",
            errors=[{"pointer": "/extension_id", "detail": "identyfikator spoza deklaracji"}],
        )
    await _check_rate(runtime, caller.sub)
    if body.kind == "viewed":
        key = f"chat:premium-viewed:{caller.sub}:{body.extension_id}:{body.session_id}"
        if not await runtime.cache.set(key, "1", nx=True, ex=VIEWED_MEMORY_SECONDS):
            return Response(status_code=202)
    async with runtime.sessions() as session, session.begin():
        await events.publish(
            session,
            runtime.outbox,
            f"chat.premium_extension.{body.kind}",
            caller.sub,
            body.model_dump(),
            current_request_id(),
        )
    return Response(status_code=202)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
