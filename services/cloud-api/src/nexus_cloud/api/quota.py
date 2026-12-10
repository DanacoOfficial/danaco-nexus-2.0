# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/quota.py
# Responsibility:   Implements the storage state route of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Stan przestrzeni konta (``GET /api/cloud/v1/quota``).

Pola przydziału Cloud (``allowance_bytes``, ``used_bytes``, ``available_bytes``,
``used_by_source``, ``measured_at``) pochodzą z pomiaru konta Nextcloud. Pola migawki
``nexus-billing`` (``limit_bytes``, ``total_used_bytes``, ``components``, ``state``) mają wartość
``null``, dopóki ``nexus-billing`` nie wystawi trasy odczytu uprawnień.
"""

from datetime import datetime

from fastapi import APIRouter, Request
from pydantic import BaseModel

from nexus_cloud.api.files import Reader
from nexus_cloud.runtime import Runtime
from nexus_cloud.storage import usage

router = APIRouter()


class Quota(BaseModel):
    """Model opisuje stan przestrzeni konta."""

    limit_bytes: int | None = None
    total_used_bytes: int | None = None
    components: dict[str, int] | None = None
    state: str | None = None
    allowance_bytes: int | None
    used_bytes: int
    available_bytes: int | None
    used_by_source: dict[str, int]
    measured_at: datetime


async def current_usage(request: Request, sub: str) -> Quota:
    """Funkcja zwraca stan przestrzeni konta ``sub`` z pamięci Valkey albo z nowego pomiaru."""
    runtime: Runtime = request.app.state.runtime
    key = f"cloud:quota:{sub}"
    cached = await runtime.valkey.get(key)
    if cached is not None:
        measured = usage.Usage.from_json(cached.decode() if isinstance(cached, bytes) else cached)
    else:
        account = await runtime.accounts.credentials(sub)
        measured = await usage.measure(await runtime.files(sub))
        async with runtime.sessions() as session, session.begin():
            await usage.save(session, sub, account.user, measured)
        await runtime.valkey.set(key, measured.to_json(), ex=usage.CACHE_SECONDS)
    return Quota(
        allowance_bytes=measured.allowance_bytes,
        used_bytes=measured.used_bytes,
        available_bytes=measured.available_bytes,
        used_by_source=measured.used_by_source,
        measured_at=measured.measured_at,
    )


@router.get("/quota")
async def quota(request: Request, caller: Reader) -> Quota:
    return await current_usage(request, caller.sub)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
