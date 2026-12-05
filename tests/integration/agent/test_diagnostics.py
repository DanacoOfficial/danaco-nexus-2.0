# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_diagnostics.py
# Responsibility:   Implements test_diagnostics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Diagnostyka środowiska agenta: kolejka zadań i odporność na błąd pojedynczej kontroli."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Run, utcnow
from nexus_agent.diagnostics import programs, run_checks
from nexus_agent.diagnostics.check import Check
from nexus_agent.diagnostics.services import QUEUE_ALARM_MIN, check_queue


def test_diagnostics_see_tasks_waiting_in_queue(tmp_path: Path) -> None:
    """Instalacja bez procesu roboczego przyjmuje zadania i nigdy ich nie wykonuje.

    Jedynym śladem jest zaległość w kolejce — dlatego diagnostyka pyta o nią wprost.
    """

    settings = Settings(
        data_dir=tmp_path / "dane",
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'kolejka.db').as_posix()}",
    )

    async def prepare(age_minutes: int) -> None:
        database = Database(settings.database_url)
        await database.create_schema()
        async with database.session() as session:
            conversation = Conversation(title="Próba")
            session.add(conversation)
            await session.flush()
            session.add(
                Run(
                    conversation_id=conversation.id,
                    status="queued",
                    created_at=utcnow() - timedelta(minutes=age_minutes),
                )
            )
        await database.close()

    async def check() -> tuple[bool, str]:
        result = await check_queue(settings)
        return result.ok, result.detail

    # Zadanie świeżo w kolejce to normalna praca, nie usterka.
    asyncio.run(prepare(0))
    assert asyncio.run(check())[0] is True

    asyncio.run(prepare(QUEUE_ALARM_MIN + 10))
    ok, details = asyncio.run(check())
    assert ok is False
    assert "proces roboczy" in details


def test_queue_diagnostics_with_long_runs(tmp_path: Path) -> None:
    """Wznowiony przebieg i komplet zajętych miejsc to zwykła praca, nie martwy proces roboczy."""

    settings = Settings(
        data_dir=tmp_path / "dane",
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'kolejka.db').as_posix()}",
        worker_concurrency=1,
    )

    async def add(**fields: Any) -> None:
        database = Database(settings.database_url)
        await database.create_schema()
        async with database.session() as session:
            conversation = Conversation(title="Próba")
            session.add(conversation)
            await session.flush()
            session.add(Run(conversation_id=conversation.id, **fields))
        await database.close()

    async def check() -> tuple[bool, str]:
        result = await check_queue(settings)
        return result.ok, result.detail

    # Zadanie jest wznowione po wydaniu: założone godziny temu, ale w kolejce dopiero od chwili.
    long_ago = utcnow() - timedelta(hours=5)
    asyncio.run(add(status="queued", created_at=long_ago, heartbeat_at=utcnow(), attempt=1))
    assert asyncio.run(check())[0] is True

    # Zaległość przy komplecie zajętych miejsc: zadanie czeka na miejsce, nie na proces.
    asyncio.run(add(status="running", heartbeat_at=utcnow()))
    asyncio.run(add(status="queued", created_at=utcnow() - timedelta(minutes=QUEUE_ALARM_MIN + 10)))
    ok, details = asyncio.run(check())
    assert ok is True and "wolne miejsce" in details


def test_diagnostics_survive_single_check_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    """Po to uruchamia się diagnostykę, żeby zobaczyć wszystko, co nie działa.

    Kontrola mowy wywoływała `ffmpeg`; brak programu wychodził jako `FileNotFoundError`
    i przerywał diagnostyka w połowie — reszty kontroli nikt już nie zobaczył.
    """

    def burst() -> Check:
        raise FileNotFoundError(2, "No such file or directory", "ffmpeg")

    monkeypatch.setattr(programs, "check_font", burst)

    results = run_checks(Settings(database_url="sqlite+aiosqlite:///:memory:"))

    interrupted = [result for result in results if result.name == "kontrola przerwana"]
    assert len(interrupted) == 1
    assert "ffmpeg" in interrupted[0].detail
    # Pozostałe kontrole i tak się wykonały.
    assert len(results) > 5

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
