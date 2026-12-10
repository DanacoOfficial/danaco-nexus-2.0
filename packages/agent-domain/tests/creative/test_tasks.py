# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/creative/test_tasks.py
# Responsibility:   Implements test_tasks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Zadania w tle modułów twórczych: stany, błędy, konta, limity i uruchamianie narzędzia."""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI, HTTPException

from nexus_agent.config import Settings
from nexus_agent.creative import tasks
from nexus_agent.creative.tasks import Job, JobRegistry, job_registry, start_tool_job
from nexus_agent.tools.base import FileRef, ToolCancelled, ToolError


async def _finish(job: Job) -> None:
    assert job.task is not None
    await job.task


async def test_job_outcomes_and_masked_internal_errors() -> None:
    registry = JobRegistry()

    async def ok(job: Job) -> dict[str, Any]:
        job.progress = "połowa"
        return {"wynik": 1}

    async def tool_error(_job: Job) -> dict[str, Any]:
        raise ToolError("Nieobsługiwany format.")

    async def cancelled(_job: Job) -> dict[str, Any]:
        raise ToolCancelled()

    async def crash(_job: Job) -> dict[str, Any]:
        raise RuntimeError("/srv/dane/tajna-sciezka")

    jobs = [
        registry.start(kind, work)
        for kind, work in (("a", ok), ("b", tool_error), ("c", cancelled), ("d", crash))
    ]
    for job in jobs:
        await _finish(job)
    done, failed, stopped, crashed = jobs
    assert done.payload() == {
        "id": done.id,
        "kind": "a",
        "status": "done",
        "progress": "połowa",
        "result": {"wynik": 1},
        "error": "",
    }
    assert failed.status == "failed" and failed.error == "Nieobsługiwany format."
    assert stopped.status == "cancelled" and stopped.error == "Zadanie anulowane."
    assert (
        crashed.status == "failed"
        and "tajna" not in crashed.error
        and crashed.id[:8] in crashed.error
    )
    assert all(job.finished is not None for job in jobs)


async def test_cancel_marks_finished_work_cancelled_and_owner_isolation() -> None:
    registry = JobRegistry()
    owner, stranger = uuid.uuid4(), uuid.uuid4()
    gate = asyncio.Event()

    async def wait(_job: Job) -> dict[str, Any]:
        await gate.wait()
        return {}

    job = registry.start("obraz", wait, owner)
    assert registry.get(job.id, owner) is job and registry.get(job.id) is job
    with pytest.raises(HTTPException) as missing:
        registry.get(job.id, stranger)
    assert missing.value.status_code == 404
    registry.cancel(job.id, owner)
    gate.set()
    await _finish(job)
    assert job.status == "cancelled"


async def test_prune_drops_expired_and_refuses_when_full(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registry = JobRegistry()

    async def quick(_job: Job) -> dict[str, Any]:
        return {}

    old = registry.start("stare", quick)
    await _finish(old)
    old.finished = 1.0
    fresh = registry.start("nowe", quick)
    with pytest.raises(HTTPException):
        registry.get(old.id)
    await _finish(fresh)

    monkeypatch.setattr(tasks, "MAX_JOBS", 2)
    second = registry.start("drugie", quick)
    await _finish(second)
    third = registry.start("trzecie", quick)
    with pytest.raises(HTTPException):
        registry.get(fresh.id)
    gate = asyncio.Event()

    async def blocked(_job: Job) -> dict[str, Any]:
        await gate.wait()
        return {}

    registry._jobs.clear()
    registry.start("x", blocked)
    registry.start("y", blocked)
    with pytest.raises(HTTPException) as full:
        registry.start("z", quick)
    assert full.value.status_code == 429
    await registry.close()
    await _finish(third)


def test_job_registry_is_created_once_per_app() -> None:
    app = FastAPI()
    first = job_registry(app)
    assert job_registry(app) is first and app.state.creative_jobs is first


class _Tool:
    def __init__(self, failure: Exception | None = None) -> None:
        self.failure = failure
        self.seen: list[Any] = []

    def parse(self, arguments: dict[str, Any]) -> dict[str, Any]:
        if "zle" in arguments:
            raise ToolError("Nieprawidłowe argumenty.")
        return arguments

    def handler(self, context: Any, parsed: dict[str, Any]) -> Any:
        if self.failure is not None:
            raise self.failure
        reference = context.file(parsed["file"])
        context.progress("praca")
        self.seen.append(reference.name)
        return SimpleNamespace(summary="Gotowe", files=["wynik.png"], data={"n": 1})


class _Files:
    def __init__(self, _database: Any, _storage: Any, owner: uuid.UUID) -> None:
        self.owner = owner

    async def resolve(self, file_id: uuid.UUID) -> FileRef:
        if file_id == _Files.missing:
            raise ToolError("brak")
        return FileRef(
            file_id, "zdjecie.jpg", "image/jpeg", 10, Path("/nie/istnieje"), {}
        )

    async def store_outputs(
        self, _conversation: Any, _run: Any, files: list[str]
    ) -> list[dict[str, str]]:
        return [{"name": name} for name in files]

    missing = uuid.uuid4()


def _app(tmp_path: Path) -> FastAPI:
    app = FastAPI()
    app.state.settings = Settings(data_dir=tmp_path / "data")
    app.state.database = None
    app.state.storage = None
    return app


async def test_start_tool_job_runs_tool_and_stores_outputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tool = _Tool()
    monkeypatch.setattr("nexus_agent.tools.registry.get", lambda _name: tool)
    monkeypatch.setattr(tasks, "FileService", _Files)
    app = _app(tmp_path)
    owner = uuid.uuid4()
    file_id = uuid.uuid4()
    mask = tmp_path / "mask.png"
    mask.write_bytes(b"x")
    extra = FileRef(uuid.uuid4(), "mask.png", "image/png", 1, mask, {})

    job = await start_tool_job(
        app, owner, "photo_erase", {"file": str(file_id)}, [str(file_id)], [extra]
    )
    await _finish(job)
    assert (
        job.error == ""
        and job.status == "done"
        and job.owner == owner
        and job.progress == "praca"
    )
    assert job.result == {
        "summary": "Gotowe",
        "files": [{"name": "wynik.png"}],
        "data": {"n": 1},
    }
    assert tool.seen == ["zdjecie.jpg"] and not mask.exists()

    outside = await start_tool_job(
        app, owner, "photo_erase", {"file": str(uuid.uuid4())}, []
    )
    await _finish(outside)
    assert outside.status == "failed" and "nie jest dostępny" in outside.error


async def test_start_tool_job_rejects_bad_arguments_and_unknown_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("nexus_agent.tools.registry.get", lambda _name: _Tool())
    monkeypatch.setattr(tasks, "FileService", _Files)
    app = _app(tmp_path)
    with pytest.raises(HTTPException) as invalid:
        await start_tool_job(app, uuid.uuid4(), "photo_erase", {"zle": 1}, [])
    assert invalid.value.status_code == 422
    for file_id in ("nie-uuid", str(_Files.missing)):
        with pytest.raises(HTTPException) as missing:
            await start_tool_job(app, uuid.uuid4(), "photo_erase", {}, [file_id])
        assert missing.value.status_code == 404


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
