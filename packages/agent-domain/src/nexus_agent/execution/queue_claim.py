# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/execution/queue_claim.py
# Responsibility:   Implements queue_claim.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Pobieranie oczekujących przebiegów z bazy i odzyskiwanie przebiegów osieroconych."""

from __future__ import annotations

import uuid
from datetime import timedelta

from sqlalchemy import text, update

from nexus_agent.db import Database, Run, utcnow

STALE_AFTER = timedelta(minutes=3)

_CLAIM_TEMPLATE = """
UPDATE runs SET status = 'running', worker_id = :worker, started_at = COALESCE(started_at, {now}),
    heartbeat_at = {now}
WHERE id = (
    SELECT r.id FROM runs r
    WHERE r.status = 'queued'
      AND NOT EXISTS (SELECT 1 FROM runs o WHERE o.conversation_id = r.conversation_id
                      AND o.status = 'running')
    ORDER BY r.created_at
    {lock}
    LIMIT 1
)
RETURNING id
"""
CLAIM_SQL = text(_CLAIM_TEMPLATE.format(now="now()", lock="FOR UPDATE SKIP LOCKED"))
# SQLite (testy, rozwój) nie zna blokad wierszy – zapisy i tak są szeregowane przez bazę.
CLAIM_SQL_SQLITE = text(_CLAIM_TEMPLATE.format(now="CURRENT_TIMESTAMP", lock=""))


async def claim_next(database: Database, worker_id: str) -> uuid.UUID | None:
    """Pobiera najstarsze oczekujące zadanie (lub ``None``)."""
    sqlite = database.engine.dialect.name == "sqlite"
    async with database.session() as session:
        value = await session.scalar(
            CLAIM_SQL_SQLITE if sqlite else CLAIM_SQL, {"worker": worker_id}
        )
    if value is None or isinstance(value, uuid.UUID):
        return value
    return uuid.UUID(str(value))


async def recover_stale_runs(database: Database, worker_id: str = "", resumes: int = 0) -> int:
    """Przebiegi osierocone: wracają do kolejki albo są przerwane.

    Przebieg „running” bez sygnału życia od ``STALE_AFTER`` należał do procesu, który padł.
    Wraca do kolejki najwyżej ``resumes`` razy, potem jest oznaczany jako przerwany. Przebiegi
    procesu ``worker_id`` są pomijane: żyją, a spóźniony sygnał życia nie może skończyć się
    drugim wykonaniem tego samego przebiegu.
    """
    stale = [Run.status == "running", Run.heartbeat_at < utcnow() - STALE_AFTER]
    if worker_id:
        stale.append(Run.worker_id != worker_id)
    async with database.session() as session:
        resumed = await session.execute(
            update(Run)
            .where(*stale, Run.attempt < resumes)
            .values(status="queued", worker_id="", heartbeat_at=utcnow(), attempt=Run.attempt + 1)
        )
        aborted = await session.execute(
            update(Run)
            .where(*stale)
            .values(
                status="failed",
                error="Zadanie przerwane (restart procesu roboczego).",
                finished_at=utcnow(),
            )
        )
        return (resumed.rowcount or 0) + (aborted.rowcount or 0)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
