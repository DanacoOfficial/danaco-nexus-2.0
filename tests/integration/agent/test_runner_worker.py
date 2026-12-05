# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_runner_worker.py
# Responsibility:   Implements test_runner_worker.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Proces roboczy: równoległe sesje, wznowienia po restarcie i odzyskiwanie przebiegów."""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from nexus_agent.account_services import AccountServices, ConfiguredPlanPolicy
from nexus_agent.config import Settings
from nexus_agent.db import (
    Conversation,
    Database,
    Run,
    RunEvent,
    utcnow,
)
from nexus_agent.engine.runner import AgentRunner
from nexus_agent.execution.queue_claim import recover_stale_runs
from nexus_agent.execution.worker import Worker
from sqlalchemy import select, update

from support.credit_ledger import InMemoryCreditLedger
from support.run_setup import add_run, events, prepare

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="grupy procesów i skrypty wykonywalne POSIX"
)


def metered(settings: Settings, ledger: InMemoryCreditLedger) -> AccountServices:
    return AccountServices(credits=ledger, plans=ConfiguredPlanPolicy(settings))


async def test_worker_runs_sessions_in_parallel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, first_run, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "sleep"
    )
    monkeypatch.setenv("FAKE_CLAUDE_SLEEP", "2")
    run_ids = [first_run]
    for index in range(3):
        conversation = Conversation(id=uuid.uuid4(), title=f"Sesja {index}")
        async with database.session() as session:
            session.add(conversation)
        run_ids.append(await add_run(database, conversation.id, "Zadanie w tle"))
    worker = Worker(settings.model_copy(update={"worker_concurrency": 4}), database)
    loop = asyncio.create_task(worker.run())
    try:
        for _ in range(300):
            async with database.session() as session:
                statuses = (
                    await session.scalars(select(Run.status).where(Run.id.in_(run_ids)))
                ).all()
            if all(value == "done" for value in statuses):
                break
            await asyncio.sleep(0.1)
    finally:
        worker.stop()
        await asyncio.wait_for(loop, 30)
    check = Database(settings.database_url)
    async with check.session() as session:
        runs = (await session.scalars(select(Run).where(Run.id.in_(run_ids)))).all()
    await check.close()
    assert [run.status for run in runs] == ["done"] * 4
    # Wszystkie cztery sesje trwały jednocześnie (każda ~2 s).
    assert max(run.started_at for run in runs) < min(run.finished_at for run in runs)


async def test_worker_restart_resumes_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Wydanie restartuje proces roboczy: przebieg wraca do kolejki, a nowy proces kontynuuje
    # tę samą rozmowę poleceniem wznowienia, z limitem czasu liczonym od pierwszego startu.
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    worker = Worker(settings.model_copy(update={"worker_stop_grace_s": 0}), database)
    loop = asyncio.create_task(worker.run())
    for _ in range(100):
        if any(event.type == "text.delta" for event in await events(database, run_id)):
            break
        await asyncio.sleep(0.1)
    worker.stop()
    await asyncio.wait_for(loop, 30)
    second_database = Database(settings.database_url)
    async with second_database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "queued" and run.attempt == 1
    first_start = run.started_at
    assert "run.failed" not in [event.type for event in await events(second_database, run_id)]

    monkeypatch.setenv("FAKE_CLAUDE_SCENARIO", "text")
    next_ = Worker(settings, second_database)
    worker_loop = asyncio.create_task(next_.run())
    try:
        for _ in range(200):
            async with second_database.session() as session:
                if await session.scalar(select(Run.status).where(Run.id == run_id)) == "done":
                    break
            await asyncio.sleep(0.1)
    finally:
        next_.stop()
        await asyncio.wait_for(worker_loop, 30)
    check = Database(settings.database_url)
    async with check.session() as session:
        run = await session.get(Run, run_id)
    await check.close()
    assert run is not None and run.status == "done" and run.started_at == first_start
    calls = [json.loads(row) for row in log.read_text(encoding="utf-8").splitlines()]
    assert len(calls) == 2 and "przerwana restartem serwera" in calls[-1]["prompt"]


async def test_exhausted_resumes_end_run_with_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    worker = Worker(
        settings.model_copy(update={"worker_stop_grace_s": 0, "run_resume_max": 0}), database
    )
    loop = asyncio.create_task(worker.run())
    for _ in range(100):
        if any(event.type == "text.delta" for event in await events(database, run_id)):
            break
        await asyncio.sleep(0.1)
    worker.stop()
    await asyncio.wait_for(loop, 30)
    check = Database(settings.database_url)
    async with check.session() as session:
        run = await session.get(Run, run_id)
        final = await session.scalar(
            select(RunEvent.type)
            .where(RunEvent.run_id == run_id)
            .order_by(RunEvent.id.desc())
            .limit(1)
        )
    await check.close()
    assert run is not None and run.status == "failed" and "przerwane" in run.error
    assert final == "run.failed"


async def test_recovery_after_failure_resumes_only_foreign_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _settings, database, _conversation_id, _run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    long_ago = utcnow() - timedelta(minutes=10)

    async def trwajacy(worker_id: str, attempt: int) -> uuid.UUID:
        conversation = Conversation(id=uuid.uuid4())
        entry = Run(
            id=uuid.uuid4(),
            conversation_id=conversation.id,
            status="running",
            worker_id=worker_id,
            heartbeat_at=long_ago,
            attempt=attempt,
        )
        async with database.session() as session:
            session.add(conversation)
            await session.flush()
            session.add(entry)
        return entry.id

    foreign = await trwajacy("inny:1", 0)
    own = await trwajacy("ten:2", 0)
    exhausted = await trwajacy("inny:1", 3)
    assert await recover_stale_runs(database, "ten:2", 3) == 2
    states = {}
    async with database.session() as session:
        for run in (foreign, own, exhausted):
            entry = await session.get(Run, run)
            assert entry is not None
            states[run] = (entry.status, entry.attempt)
    # Własny przebieg żyje (spóźniony sygnał życia nie może dać drugiego wykonania).
    assert states == {foreign: ("queued", 1), own: ("running", 0), exhausted: ("failed", 3)}


async def test_time_limit_counted_from_first_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    async with database.session() as session:
        await session.execute(
            update(Run)
            .where(Run.id == run_id)
            .values(started_at=utcnow() - timedelta(hours=25), attempt=1)
        )
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and "limit czasu" in run.error
    assert not log.exists(), "przebieg po limicie nie może już uruchomić CLI"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
