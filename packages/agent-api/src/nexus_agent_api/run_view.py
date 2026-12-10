# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/run_view.py
# Responsibility:   Implements run_view.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Kształt przebiegu w odpowiedziach API (`GET /runs`, `GET /runs/{id}`) zgodny z kontraktem."""

from __future__ import annotations

from typing import Any

from nexus_agent.db import Run
from nexus_agent.execution import queue as run_queue


def _credits(usage: dict[str, Any], key: str) -> int | None:
    value = usage.get(key)
    return int(value) if isinstance(value, int | float) and not isinstance(value, bool) else None


def run_state(run: Run) -> dict[str, Any]:
    """Funkcja zwraca pola stanu przebiegu z kontraktu.

    ``start_s`` to czas od przyjęcia do startu (``None`` przed startem). ``credits_charged`` i
    ``credit_limit_per_run`` pochodzą z ``usage`` po rozliczeniu w usłudze kredytów; do tego czasu
    mają wartość ``None``.
    """
    usage = run.usage or {}
    return {
        "id": str(run.id),
        "conversation_id": str(run.conversation_id),
        "status": run.status,
        "error": run.error,
        "end_reason": run.end_reason,
        "usage": usage,
        "start_s": run_queue.wait_s(run),
        "credits_charged": _credits(usage, "credits_charged"),
        "credit_limit_per_run": _credits(usage, "credit_limit_per_run"),
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
    }


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
