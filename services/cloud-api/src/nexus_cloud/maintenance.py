# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/maintenance.py
# Responsibility:   Runs the periodic clean-up of the cloud service database.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Okresowe sprzątanie bazy ``nexus_cloud`` w procesie roboczym.

Co ``INTERVAL_SECONDS`` proces usuwa klucze webhooków Nextclouda starsze niż
``RECEIPT_RETENTION`` (powtórzenie webhooka po tym czasie już nie przychodzi) i wpisy
``nextcloud_file_state`` plików niezmienianych dłużej niż ``FILE_STATE_RETENTION``.
"""

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

LOGGER = logging.getLogger("nexus_cloud.maintenance")

INTERVAL_SECONDS: Final = 3600.0
RECEIPT_RETENTION: Final = timedelta(days=8)
FILE_STATE_RETENTION: Final = timedelta(days=400)

_RECEIPTS: Final = text("DELETE FROM app.nextcloud_webhook_receipts WHERE received_at < :before")
_FILE_STATE: Final = text("DELETE FROM app.nextcloud_file_state WHERE updated_at < :before")


async def prune(sessions: async_sessionmaker[AsyncSession], now: datetime | None = None) -> int:
    """Funkcja usuwa przeterminowane wpisy i zwraca ich liczbę."""
    moment = now or datetime.now(UTC)
    async with sessions() as session, session.begin():
        receipts = await session.execute(_RECEIPTS, {"before": moment - RECEIPT_RETENTION})
        states = await session.execute(_FILE_STATE, {"before": moment - FILE_STATE_RETENTION})
    return int(getattr(receipts, "rowcount", 0) or 0) + int(getattr(states, "rowcount", 0) or 0)


async def run_forever(sessions: async_sessionmaker[AsyncSession], stop: asyncio.Event) -> None:
    """Funkcja sprząta bazę co ``INTERVAL_SECONDS`` do ustawienia ``stop``."""
    while not stop.is_set():
        try:
            removed = await prune(sessions)
            LOGGER.info("sprzątanie bazy: usunięto %d wpisów", removed)
        except Exception:
            # Błąd jednego przebiegu nie zatrzymuje relay zdarzeń; kolejny przebieg ponawia pracę.
            LOGGER.exception("sprzątanie bazy nie powiodło się")
        try:
            await asyncio.wait_for(stop.wait(), timeout=INTERVAL_SECONDS)
        except TimeoutError:
            continue


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
