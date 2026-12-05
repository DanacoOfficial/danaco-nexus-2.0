# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           deploy/accounts/test_build_artifact.py
# Responsibility:   Implements test_build_artifact.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Budowa artefaktu: kroki i propagacja kodu wyjścia."""

import subprocess

import build_artifact
import pytest


def test_build_runs_wheel_step_from_repository_root(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[tuple[str, ...], object]] = []

    def fake_run(
        step: tuple[str, ...], cwd: object, check: bool
    ) -> subprocess.CompletedProcess[str]:
        assert check is False
        calls.append((step, cwd))
        return subprocess.CompletedProcess(step, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert build_artifact.main() == 0
    assert calls == [(build_artifact.BUILD_STEPS[0], build_artifact.ROOT)]
    assert "accounts-api" in calls[0][0]


@pytest.mark.parametrize("code", [1, 3])
def test_build_returns_failure_code_of_step(monkeypatch: pytest.MonkeyPatch, code: int) -> None:
    monkeypatch.setattr(
        subprocess, "run", lambda step, cwd, check: subprocess.CompletedProcess(step, code)
    )
    assert build_artifact.main() == code


def test_root_is_repository_directory() -> None:
    assert (build_artifact.ROOT / "pyproject.toml").is_file()
    assert (build_artifact.ROOT / "deploy" / "accounts" / "build_artifact.py").is_file()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
