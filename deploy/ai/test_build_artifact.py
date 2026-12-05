# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           deploy/ai/test_build_artifact.py
# Responsibility:   Implements test_build_artifact.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import subprocess
from pathlib import Path

import build_artifact
import pytest


def _write_manifest(root: Path, directory: str, name: str) -> None:
    (root / directory).mkdir(parents=True)
    (root / directory / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\n', encoding="utf-8"
    )


def test_wheels_cover_every_ai_component() -> None:
    packages = build_artifact.wheel_packages()

    assert {
        "nexus-ai-builder-api",
        "nexus-ai-studio-api",
        "nexus-ai-video-api",
        "nexus-ai-audio-api",
        "nexus-ai-workspace-api",
    } <= set(packages)
    assert {"nexus-ai-builder", "nexus-media-core", "nexus-imaging"} <= set(packages)


def test_wheel_packages_reads_component_names(tmp_path: Path) -> None:
    _write_manifest(tmp_path, "services/ai-a", "proces-a")
    _write_manifest(tmp_path, "packages/ai-b", "pakiet-b")
    _write_manifest(tmp_path, "services/other-c", "obcy")

    assert build_artifact.wheel_packages(tmp_path) == ("pakiet-b", "proces-a")


def test_interfaces_built_after_wheels() -> None:
    steps = build_artifact.build_steps()

    assert steps[-1] == ("pnpm", "--filter", "./packages/ai-*", "--if-present", "run", "build")
    assert len(steps) == len(build_artifact.wheel_packages()) + 1


def test_runs_every_step_from_repository_root(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[tuple[str, ...], Path]] = []

    def fake_run(step: tuple[str, ...], cwd: Path, check: bool) -> subprocess.CompletedProcess[str]:
        assert check is False
        calls.append((step, cwd))
        return subprocess.CompletedProcess(step, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)

    assert build_artifact.main() == 0
    assert [step for step, _ in calls] == list(build_artifact.build_steps())
    assert {cwd for _, cwd in calls} == {build_artifact.ROOT}


def test_stops_at_first_failing_step(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, ...]] = []

    def fake_run(step: tuple[str, ...], cwd: Path, check: bool) -> subprocess.CompletedProcess[str]:
        calls.append(step)
        return subprocess.CompletedProcess(step, 3)

    monkeypatch.setattr(subprocess, "run", fake_run)

    assert build_artifact.main() == 3
    assert calls == [build_artifact.build_steps()[0]]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
