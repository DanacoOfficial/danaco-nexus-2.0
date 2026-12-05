# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/execution/queue.py
# Responsibility:   Implements queue.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Kolejka zadań agenta widziana od strony klienta: pozycja zadania i czas oczekiwania na start.

Plany obiecują 4–8 zadań naraz na konto, a proces roboczy ma wspólną liczbę miejsc dla
wszystkich (``DANACO_NEXUS_2_WORKER_CONCURRENCY``). Gdy miejsca są zajęte, zadanie czeka w stanie
``queued`` — dotąd bez żadnej informacji, ile przed nim jest i jak długo zwykle się czeka.

Czas oczekiwania to różnica ``started_at - created_at`` przebiegu: ``started_at`` ustawia
proces roboczy przy pierwszym podjęciu zadania (``worker.CLAIM_SQL``), więc wartość jest
zapisana dla każdego przebiegu. Pozycja odtwarza kolejność podejmowania: najstarsze zadania
w kolejce idą pierwsze (``ORDER BY created_at``).
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select

from nexus_agent.db import Database, Run, utcnow

#: Cel z planu lejka: 90% zadań rusza w ciągu minuty.
P90_TARGET_S = 60.0


def wait_s(run: Run) -> float | None:
    """Ile sekund zadanie czekało na start (``None``, dopóki nie ruszyło)."""
    if run.started_at is None or run.created_at is None:
        return None
    return max(0.0, (run.started_at - run.created_at).total_seconds())


async def position(database: Database, run: Run) -> int | None:
    """Funkcja zwraca miejsce zadania w kolejce (1 — następne do podjęcia); poza stanem ``queued``
    zwraca ``None``."""
    if run.status != "queued":
        return None
    async with database.session() as session:
        before = await session.scalar(
            select(func.count())
            .select_from(Run)
            .where(Run.status == "queued", Run.created_at < run.created_at, Run.id != run.id)
        )
    return int(before or 0) + 1


def _percentyl(values: list[float], share: float) -> float:
    """Funkcja zwraca percentyl metodą najbliższej rangi (bez interpolacji) — dla listy
    posortowanej."""
    index = max(0, min(len(values) - 1, math.ceil(share * len(values)) - 1))
    return values[index]


async def wait_statistics(
    database: Database, period: timedelta = timedelta(days=1)
) -> dict[str, Any]:
    """Mediana i p90 czasu oczekiwania przebiegów, które ruszyły w ``okres`` wstecz."""
    od: datetime = utcnow() - period
    async with database.session() as session:
        rows = (
            await session.execute(
                select(Run.created_at, Run.started_at).where(
                    Run.started_at.is_not(None), Run.started_at >= od
                )
            )
        ).all()
    times = sorted(
        max(0.0, (start - created).total_seconds()) for created, start in rows if created and start
    )
    if not times:
        return {"n": 0, "mediana_s": None, "p90_s": None}
    return {"n": len(times), "mediana_s": _percentyl(times, 0.5), "p90_s": _percentyl(times, 0.9)}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
