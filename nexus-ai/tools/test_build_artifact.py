# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import subprocess
import tomllib
from pathlib import Path

import build_artifact
import pytest


def test_wheels_cover_every_workspace_member() -> None:
    pyproject = tomllib.loads((build_artifact.ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    members = pyproject["tool"]["uv"]["workspace"]["members"]
    packages = build_artifact.wheel_packages()

    assert len(packages) == len(members)
    assert {"nexus-builder-api", "nexus-studio-api", "nexus-video-api", "audio-api"} <= set(
        packages
    )
    assert {"nexus-workspace-api", "nexus-media-core", "nexus-imaging"} <= set(packages)


def test_wheel_packages_reads_member_names(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[tool.uv.workspace]\nmembers = ["apps/a", "packages/b"]\n', encoding="utf-8"
    )
    for member, name in (("apps/a", "proces-a"), ("packages/b", "pakiet-b")):
        (tmp_path / member).mkdir(parents=True)
        (tmp_path / member / "pyproject.toml").write_text(
            f'[project]\nname = "{name}"\n', encoding="utf-8"
        )

    assert build_artifact.wheel_packages(tmp_path) == ("proces-a", "pakiet-b")


def test_interfaces_built_in_every_workspace_package() -> None:
    steps = build_artifact.build_steps()

    assert steps[-1] == ("pnpm", "--recursive", "--if-present", "run", "build")
    assert len(steps) == len(build_artifact.wheel_packages()) + 1


def test_release_includes_every_module() -> None:
    release = tomllib.loads(
        (build_artifact.ROOT / "nexus-release.toml").read_text(encoding="utf-8")
    )
    include = set(release["build"]["include"])

    assert {"dist/wheels/", "migrations/", "deploy/", "uv.lock"} <= include
    assert {"packages/builder/ui/dist/", "packages/workspace/ui/dist/"} <= include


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
