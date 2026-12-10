# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/premium_extension_events.py
# Responsibility:   Implements the Premium funnel event route of Nexus Cloud.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasa zdarzeń lejka Premium (``POST /api/cloud/v1/premium-extension-events``).

Interfejs zgłasza pokazanie (``viewed``) i użycie (``activated``) punktu rozszerzenia z
deklaracji ``premium-extensions.json``. Usługa publikuje ``cloud.premium_extension.viewed`` albo
``cloud.premium_extension.activated`` przez ``event_outbox``. Konto ma limit 60 żądań na minutę,
a pokazanie jednego punktu w jednej karcie jest publikowane raz.
"""

from typing import Annotated, Final, Literal

from fastapi import APIRouter, Request, Response
from nexus_api_contracts.problems import ProblemError
from nexus_events.envelope import build_event
from pydantic import BaseModel, Field

from nexus_cloud import audit
from nexus_cloud.api.files import Reader
from nexus_cloud.extensions import extension_points
from nexus_cloud.runtime import Runtime

router = APIRouter()

SOURCE: Final = "nexus-cloud/api"
REQUESTS_PER_MINUTE: Final = 60
WINDOW_SECONDS: Final = 60
VIEWED_MEMORY_SECONDS: Final = 24 * 3600
FREE_PLAN: Final = "free"
UUID_PATTERN: Final = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"


class PremiumExtensionEvent(BaseModel):
    extension_id: str = Field(min_length=1, max_length=120)
    kind: Literal["viewed", "activated"]
    surface: Literal["web", "pwa", "desktop", "mobile", "one_webui"]
    session_id: Annotated[str, Field(pattern=UUID_PATTERN)]


def _plan(raw: object) -> str:
    return raw if isinstance(raw, str) and raw else FREE_PLAN


def _check_point(extension_id: str, plan: str) -> None:
    point = extension_points().get(extension_id)
    if point is None or (plan == FREE_PLAN and point.free_behavior == "hidden"):
        raise ProblemError(
            "validation-failed",
            "Punkt rozszerzenia nie należy do deklaracji Nexus Cloud.",
            errors=[{"pointer": "/extension_id", "detail": "identyfikator spoza deklaracji"}],
        )


async def _check_rate(runtime: Runtime, sub: str) -> None:
    key = f"cloud:{runtime.settings.environment}:premium-events:rate:{sub}"
    count = await runtime.valkey.incr(key)
    if count == 1:
        await runtime.valkey.expire(key, WINDOW_SECONDS)
    if count > REQUESTS_PER_MINUTE:
        remaining = await runtime.valkey.ttl(key)
        raise ProblemError(
            "too-many-requests",
            "Zbyt wiele zdarzeń punktów rozszerzeń w ciągu minuty.",
            limit_scope="account",
            retry_after_seconds=max(int(remaining), 1),
        )


async def _first_view(runtime: Runtime, sub: str, body: PremiumExtensionEvent) -> bool:
    key = (
        f"cloud:{runtime.settings.environment}:premium-events:viewed:"
        f"{sub}:{body.extension_id}:{body.session_id}"
    )
    return bool(await runtime.valkey.set(key, "1", nx=True, ex=VIEWED_MEMORY_SECONDS))


@router.post("/premium-extension-events", status_code=202)
async def record_premium_extension_event(
    request: Request, caller: Reader, body: PremiumExtensionEvent
) -> Response:
    runtime: Runtime = request.app.state.runtime
    plan = _plan(caller.raw.get("nexus_plan"))
    _check_point(body.extension_id, plan)
    await _check_rate(runtime, caller.sub)
    if body.kind == "viewed" and not await _first_view(runtime, caller.sub, body):
        return Response(status_code=202)
    data: dict[str, str] = {
        "extension_id": body.extension_id,
        "plan": plan,
        "surface": body.surface,
        "session_id": body.session_id,
    }
    if body.kind == "activated":
        data["target"] = "offer" if plan == FREE_PLAN else "service"
    envelope = build_event(
        f"cloud.premium_extension.{body.kind}",
        source=SOURCE,
        subject=caller.sub,
        data=data,
        request_id=audit.request_id_of(request),
    )
    async with runtime.sessions() as session, session.begin():
        await runtime.outbox.add(session, envelope)
    return Response(status_code=202)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
