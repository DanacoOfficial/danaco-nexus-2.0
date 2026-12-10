# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/execution/test_worker_metrics.py
# Responsibility:   Implements test_worker_metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Metryki procesu roboczego: przebiegi i narzędzia z bazy, miejsca, nasłuch ``/metrics``."""

from __future__ import annotations

import socket
import urllib.request
from collections.abc import AsyncIterator
from datetime import timedelta
from pathlib import Path

import pytest
from prometheus_client import generate_latest

from nexus_agent.db import Conversation, Database, Run, ToolCall, utcnow
from nexus_agent.execution import metrics as worker_metrics
from nexus_agent.execution.metrics import WorkerMetrics


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    db = Database(f"sqlite+aiosqlite:///{(tmp_path / 'worker.db').as_posix()}")
    await db.create_schema()
    yield db
    await db.engine.dispose()


def _value(metrics: WorkerMetrics, name: str, **labels: str) -> float | None:
    return metrics.registry.get_sample_value(name, labels)


async def _run(
    database: Database,
    status: str,
    end_reason: str | None = None,
    meta: dict[str, str] | None = None,
) -> Run:
    now = utcnow()
    conversation = Conversation(meta=meta or {})
    async with database.session() as session:
        session.add(conversation)
        await session.flush()
        run = Run(
            conversation_id=conversation.id,
            status=status,
            end_reason=end_reason,
            created_at=now - timedelta(seconds=3),
            started_at=now - timedelta(seconds=2) if status != "queued" else None,
            finished_at=now if status not in ("queued", "running") else None,
        )
        session.add(run)
        await session.flush()
        session.add(
            ToolCall(
                run_id=run.id,
                tool_use_id="t1",
                name="web_search",
                status="done",
                duration_ms=1500,
            )
        )
        session.add(
            ToolCall(
                run_id=run.id,
                tool_use_id="t2",
                name="run_program",
                status="error",
                duration_ms=200,
            )
        )
    return run


async def test_record_run_counts_outcome_and_tools(database: Database) -> None:
    metrics = WorkerMetrics.create("1.2.3", "abc", "test")
    done = await _run(database, "done", meta={"mode": "research", "source_app": "ai"})
    await metrics.record_run(database, done.id)
    limited = await _run(database, "failed", end_reason="kredyty")
    await metrics.record_run(database, limited.id)
    running = await _run(database, "running")
    await metrics.record_run(database, running.id)

    labels = {
        "mode": "research",
        "source_app": "ai",
        "service": "agent",
        "status": "completed",
        "end_reason": "",
    }
    assert _value(metrics, "nexus_agent_runs_total", **labels) == 1
    limit = {
        "mode": "chat",
        "source_app": "agent",
        "service": "agent",
        "status": "limit",
        "end_reason": "kredyty",
    }
    assert _value(metrics, "nexus_agent_runs_total", **limit) == 1
    jobs = {
        "kind": "agent_run",
        "job_type": "research",
        "source_service": "ai",
        "status": "succeeded",
    }
    assert _value(metrics, "nexus_agent_jobs_total", **jobs) == 1
    assert (
        _value(
            metrics, "nexus_agent_tool_calls_total", tool="web_search", status="done"
        )
        == 2
    )
    assert (
        _value(
            metrics, "nexus_agent_tool_calls_total", tool="run_program", status="error"
        )
        == 2
    )
    assert (
        _value(metrics, "nexus_agent_tool_call_duration_seconds_sum", tool="web_search")
        == 3.0
    )
    assert (
        _value(
            metrics,
            "nexus_agent_run_duration_seconds_count",
            mode="research",
            service="agent",
        )
        == 1
    )
    assert _value(metrics, "nexus_agent_start_seconds_count", kind="agent_run") == 2
    assert (
        _value(
            metrics,
            "nexus_agent_build_info",
            version="1.2.3",
            commit="abc",
            env="test",
            process="worker",
        )
        == 1
    )
    text = generate_latest(metrics.registry).decode()
    assert str(done.id) not in text and str(done.conversation_id) not in text


async def test_record_run_ignores_missing_run(database: Database) -> None:
    metrics = WorkerMetrics.create("1")
    import uuid

    await metrics.record_run(database, uuid.uuid4())
    assert "nexus_agent_runs_total{" not in generate_latest(metrics.registry).decode()


def test_capacity_and_listener() -> None:
    metrics = WorkerMetrics.create("1")
    metrics.set_capacity(24, 3)
    assert _value(metrics, "nexus_agent_workers", state="capacity") == 24
    assert _value(metrics, "nexus_agent_workers", state="busy") == 3
    assert (
        _value(metrics, "nexus_agent_jobs_active", kind="agent_run", state="running")
        == 3
    )
    assert worker_metrics.serve(metrics, 0) is False

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    assert worker_metrics.serve(metrics, port) is True
    with urllib.request.urlopen(
        f"http://127.0.0.1:{port}/metrics", timeout=5
    ) as response:
        assert b"nexus_agent_workers" in response.read()
    assert worker_metrics.serve(metrics, port) is False, (
        "port zajęty: proces działa dalej bez drugiego nasłuchu"
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
