# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_cleanup.py
# Responsibility:   Implements test_check_cleanup.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Sprzątanie”: sprzątanie po przebiegu."""

from __future__ import annotations

import subprocess

from nexus_releases.gate import engine
from nexus_releases.gate import run as module
from nexus_releases.gate.checks.cleanup import cleanup
from nexus_releases.gate.context import Context
from nexus_releases.gate.registry import Check
from nexus_releases.gate.result import Outcome

from .conftest import check_notes, check_result


def test_directory_before_run_remains(create_repository, run_checks) -> None:
    repo = create_repository({})
    (repo / "tmp.stary").mkdir()
    report = run_checks(repo, 27, local=True)
    assert check_result(report, 27) == "green", check_notes(report, 27)
    assert (repo / "tmp.stary").exists()


def test_removes_new_directories_and_ends_processes(create_repository, monkeypatch) -> None:
    repo = create_repository({})
    process = subprocess.Popen(["sleep", "60"], start_new_session=True)
    module._LIVE_GROUPS.add(process.pid)

    def litters(context: Context) -> Outcome:
        (context.work_dir / "sample_base").mkdir()
        (repo / "tmp.run").mkdir()
        (repo / ".tmp" / "klienci-1").mkdir(parents=True)
        return Outcome.green("probna")

    pr = frozenset({"pr"})
    monkeypatch.setattr(
        engine,
        "CHECKS",
        {
            1: Check(1, "Zasmieca", litters, None, None, pr),
            27: Check(27, "Sprzątanie", cleanup, None, None, pr),
        },
    )
    entry = engine.run_gate(repo, local=True).checks[-1]
    assert entry.result == "green"
    assert entry.counts == {"processes": 1, "removed": 3}
    assert not (repo / "tmp.run").exists()
    assert not (repo / ".tmp" / "klienci-1").exists()
    process.wait(timeout=5)
    assert process.returncode == -9

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
