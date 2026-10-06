import subprocess
from pathlib import Path

import build_artifact
import pytest


def test_runs_every_step_from_repository_root(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[tuple[str, ...], Path]] = []

    def fake_run(step: tuple[str, ...], cwd: Path, check: bool) -> subprocess.CompletedProcess[str]:
        assert check is False
        calls.append((step, cwd))
        return subprocess.CompletedProcess(step, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)

    assert build_artifact.main() == 0
    assert [step for step, _ in calls] == list(build_artifact.BUILD_STEPS)
    assert {cwd for _, cwd in calls} == {build_artifact.ROOT}
    assert (build_artifact.ROOT / "pyproject.toml").is_file()


def test_stops_at_first_failing_step(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, ...]] = []

    def fake_run(step: tuple[str, ...], cwd: Path, check: bool) -> subprocess.CompletedProcess[str]:
        calls.append(step)
        return subprocess.CompletedProcess(step, 3)

    monkeypatch.setattr(subprocess, "run", fake_run)

    assert build_artifact.main() == 3
    assert calls == [build_artifact.BUILD_STEPS[0]]
