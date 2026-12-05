# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_engine.py
# Responsibility:   Implements test_engine.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Testy silnika kontroli jakości na kontrolach próbnych."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

from nexus_releases.cli import main
from nexus_releases.errors import ReleaseError, UsageError
from nexus_releases.gate import engine
from nexus_releases.gate.context import Context
from nexus_releases.gate.registry import Check
from nexus_releases.gate.result import Outcome
from nexus_releases.gate.run import run_command

from .conftest import RepositoryFactory


def _check(number: int, function, profiles: set[str] | None = None) -> Check:
    return Check(
        number,
        f"Próbna {number}",
        function,
        None if profiles is None else frozenset(profiles),
        None,
        frozenset({"pr", "push"}),
    )


def _green(_: Context) -> Outcome:
    return Outcome.green("sample", "1.0", count=2)


def _red(_: Context) -> Outcome:
    return Outcome.red("sample", ["naruszenie"])


def _raises(_: Context) -> Outcome:
    raise ValueError("zepsuty plik")


@pytest.fixture
def checks(monkeypatch: pytest.MonkeyPatch) -> dict[int, Check]:
    patched: dict[int, Check] = {}
    monkeypatch.setattr(engine, "CHECKS", patched)
    return patched


def test_green_gate_saves_report(
    create_repository: RepositoryFactory, checks: dict[int, Check], tmp_path: Path
) -> None:
    checks[1] = _check(1, _green)
    repo = create_repository({})
    report = engine.run_gate(repo, report=tmp_path / "r.json")
    assert report.green
    data = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert data["checks"][0]["counts"] == {"count": 2}
    assert data["free_list_version"]
    assert data["preview"] is False


def test_red_check_and_exception(
    create_repository: RepositoryFactory, checks: dict[int, Check]
) -> None:
    checks[1] = _check(1, _red)
    checks[2] = _check(2, _raises)
    report = engine.run_gate(create_repository({}))
    assert [entry.number for entry in report.red()] == [1, 2]
    assert "ValueError: zepsuty plik" in report.checks[1].notes[0]


def test_skips_checks_outside_profile_and_selects_numbers(
    create_repository: RepositoryFactory, checks: dict[int, Check]
) -> None:
    checks[1] = _check(1, _red, {"python"})
    checks[2] = _check(2, _green)
    checks[3] = _check(3, _red)
    report = engine.run_gate(create_repository({}), numbers={1, 2})
    assert [(w.number, w.result) for w in report.checks] == [(1, "skipped"), (2, "green")]


def test_cleanup_goes_last(create_repository: RepositoryFactory, checks: dict[int, Check]) -> None:
    checks[27] = _check(27, _green)
    checks[5] = _check(5, _green)
    report = engine.run_gate(create_repository({}))
    assert [entry.number for entry in report.checks] == [5, 27]


def test_dirty_tree_requires_local_mode(
    create_repository: RepositoryFactory, checks: dict[int, Check]
) -> None:
    checks[1] = _check(1, _green)
    repo = create_repository({})
    (repo / "nowy.txt").write_text("x", encoding="utf-8")
    with pytest.raises(ReleaseError, match="nie jest czyste"):
        engine.run_gate(repo)
    report = engine.run_gate(repo, local=True)
    assert report.preview


def test_profile_outside_release(
    create_repository: RepositoryFactory, checks: dict[int, Check]
) -> None:
    with pytest.raises(UsageError, match="spoza"):
        engine.run_gate(create_repository({}), profiles=["python"])


def test_work_directory_disappears_after_interruption(
    create_repository: RepositoryFactory, checks: dict[int, Check]
) -> None:
    paths: list[Path] = []

    def interrupts(context: Context) -> Outcome:
        paths.append(context.work_dir)
        (context.work_dir / "smiec").write_text("x", encoding="utf-8")
        raise KeyboardInterrupt

    checks[1] = _check(1, interrupts)
    with pytest.raises(KeyboardInterrupt):
        engine.run_gate(create_repository({}))
    assert not paths[0].exists()


def test_cli_exit_code_and_free_without_ai(
    create_repository: RepositoryFactory, checks: dict[int, Check], tmp_path: Path
) -> None:
    checks[1] = _check(1, _green)
    checks[6] = _check(6, _red)
    repo = create_repository({})
    report = str(tmp_path / "r.json")
    assert main(["gate", "--directory", str(repo), "--checks", "1", "--report", report]) == 0
    assert main(["gate", "free-without-ai", "--directory", str(repo), "--report", report]) == 1
    assert main(["gate", "--directory", str(repo), "--profile", "python"]) == 2


def test_run_via_module(create_repository: RepositoryFactory, tmp_path: Path) -> None:
    repo = create_repository({})
    start = time.monotonic()
    result = run_command(
        [
            sys.executable,
            "-m",
            "nexus_releases",
            "gate",
            "--directory",
            str(repo),
            "--checks",
            "999",
        ],
        Path(__file__).resolve().parents[2],
        env={"PYTHONPATH": str(Path(__file__).resolve().parents[2] / "src")},
    )
    assert result.code == 0, result.output
    assert "Kontrola jakości: zielona" in result.output
    assert time.monotonic() - start < 30


def test_report_records_head_commit(
    create_repository: RepositoryFactory, checks: dict[int, Check], tmp_path: Path
) -> None:
    checks[1] = _check(1, _green)
    repo = create_repository({})
    file = tmp_path / "gate-report.json"
    report = engine.run_gate(repo, report=file)
    head = run_command(["git", "rev-parse", "HEAD"], repo, limit_s=60).output.strip()
    assert report.commit == head
    assert json.loads(file.read_text(encoding="utf-8"))["commit"] == head

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
