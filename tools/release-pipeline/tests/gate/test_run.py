# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_run.py
# Responsibility:   Implements test_run.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Testy uruchamiania poleceń i wyniku kontroli."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from nexus_releases.gate import run as module
from nexus_releases.gate.result import CheckResult, Outcome, Report
from nexus_releases.gate.run import (
    TIMEOUT_CODE,
    TOOL_MISSING_CODE,
    in_background,
    run_command,
    tool_version,
)


def test_returns_code_and_output(tmp_path: Path) -> None:
    result = run_command(["sh", "-c", "echo a; echo b >&2; exit 3"], tmp_path)
    assert result.code == 3
    assert not result.ok
    assert "a" in result.output and "b" in result.output


def test_missing_program(tmp_path: Path) -> None:
    result = run_command(["program-ktorego-nie-ma"], tmp_path)
    assert result.code == TOOL_MISSING_CODE
    assert "program-ktorego-nie-ma" in result.output


def test_limit_kills_whole_group(tmp_path: Path) -> None:
    marker = tmp_path / "wnuk.pid"
    script = f"sleep 60 & echo $! > {marker}; wait"
    result = run_command(["sh", "-c", script], tmp_path, limit_s=1)
    assert result.code == TIMEOUT_CODE
    pid = int(marker.read_text())
    assert not _alive(pid)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    state = Path(f"/proc/{pid}/stat")
    return state.exists() and state.read_text().split()[2] != "Z"


def test_background_kills_process_that_left_the_group(tmp_path: Path) -> None:
    """Jak `pnpm run preview`: rodzic kończy się, a serwer żyje dalej we własnej sesji."""
    marker = tmp_path / "serwer.pid"
    script = f"setsid sleep 60 & echo $! > {marker}"
    with in_background(["sh", "-c", script], tmp_path):
        deadline = time.monotonic() + 5
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        pid = int(marker.read_text())
        assert _alive(pid)
    assert not _alive(pid)


def test_terminate_processes_without_live_groups() -> None:
    assert module.terminate_processes() == 0


def test_tool_version(tmp_path: Path) -> None:
    assert tool_version("sh", tmp_path, "-c") == ""
    assert tool_version("program-ktorego-nie-ma", tmp_path) == ""
    assert tool_version("git", tmp_path).startswith("git version")


def test_outcome_from_notes() -> None:
    assert Outcome.from_notes("x", []).result == "green"
    red = Outcome.from_notes("x", ["error"], counts=1)
    assert red.result == "red"
    assert red.notes == ["error"]
    assert Outcome.skipped("reason").result == "skipped"


def test_report_saved(tmp_path: Path) -> None:
    report = Report(["python"], "pr", False, "abc")
    report.checks.append(CheckResult(1, "Wersje", "python", "3.12", "green", {"a": 1}, 0.1, []))
    assert report.green
    report.checks.append(CheckResult(3, "Sekrety", "gitleaks", "8", "red", {}, 0.2, ["x"]))
    assert not report.green
    assert [entry.number for entry in report.red()] == [3]
    file = tmp_path / "report.json"
    report.save(file)
    data = json.loads(file.read_text(encoding="utf-8"))
    assert data["result"] == "red"
    assert data["preview"] is False
    assert data["checks"][0]["name"] == "Wersje"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
