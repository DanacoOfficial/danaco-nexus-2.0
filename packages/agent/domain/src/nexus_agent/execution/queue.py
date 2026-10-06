"""Kolejka zadań agenta widziana od strony klienta: pozycja zadania i czas oczekiwania na start.

Plany obiecują 4–8 zadań naraz na konto, a proces roboczy ma wspólną liczbę miejsc dla
wszystkich (``NEXUS_WORKER_CONCURRENCY``). Gdy miejsca są zajęte, zadanie czeka w stanie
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

#: Cel z planu lejka (S21): 90% zadań rusza w ciągu minuty.
CEL_P90_S = 60.0


def oczekiwanie_s(run: Run) -> float | None:
    """Ile sekund zadanie czekało na start (``None``, dopóki nie ruszyło)."""
    if run.started_at is None or run.created_at is None:
        return None
    return max(0.0, (run.started_at - run.created_at).total_seconds())


async def pozycja(database: Database, run: Run) -> int | None:
    """Miejsce zadania w kolejce (1 — następne do podjęcia); ``None`` poza stanem ``queued``."""
    if run.status != "queued":
        return None
    async with database.session() as session:
        przed = await session.scalar(
            select(func.count())
            .select_from(Run)
            .where(Run.status == "queued", Run.created_at < run.created_at, Run.id != run.id)
        )
    return int(przed or 0) + 1


def _percentyl(wartosci: list[float], udzial: float) -> float:
    """Percentyl metodą najbliższej rangi (bez interpolacji) — dla listy posortowanej."""
    indeks = max(0, min(len(wartosci) - 1, math.ceil(udzial * len(wartosci)) - 1))
    return wartosci[indeks]


async def statystyka_oczekiwania(database: Database, okres: timedelta = timedelta(days=1)) -> dict[str, Any]:
    """Mediana i p90 czasu oczekiwania przebiegów, które ruszyły w ``okres`` wstecz."""
    od: datetime = utcnow() - okres
    async with database.session() as session:
        wiersze = (
            await session.execute(
                select(Run.created_at, Run.started_at).where(
                    Run.started_at.is_not(None), Run.started_at >= od
                )
            )
        ).all()
    czasy = sorted(
        max(0.0, (start - utworzone).total_seconds()) for utworzone, start in wiersze if utworzone and start
    )
    if not czasy:
        return {"n": 0, "mediana_s": None, "p90_s": None}
    return {"n": len(czasy), "mediana_s": _percentyl(czasy, 0.5), "p90_s": _percentyl(czasy, 0.9)}
