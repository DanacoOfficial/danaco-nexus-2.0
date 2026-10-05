"""Polecenia `nexus-releases repository create|check` na repozytorium próbnym."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from nexus_releases.cli import main

from .factory import IDENTITY, PLATFORM_SHA, git

GATE = ".github/workflows/gate.yml"


@pytest.fixture(autouse=True)
def git_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)


def _create(directory: Path, *extra: str, identifier: str = "trial") -> int:
    return main(
        ["repository", "create", identifier, "--directory", str(directory)]
        + ["--platform-sha", PLATFORM_SHA, *extra]
    )


def _check(directory: Path) -> int:
    return main(["repository", "check", "--directory", str(directory)])


@pytest.fixture
def trial(tmp_path_factory: pytest.TempPathFactory) -> Path:
    directory = tmp_path_factory.mktemp("trial") / "nexus-trial"
    assert _create(directory) == 0
    return directory


def test_trial_repository_is_created_and_checks_clean(trial: Path, capsys) -> None:
    for name in ("uv.lock", "pnpm-lock.yaml", "nexus-release.toml", "apps/README.md"):
        assert (trial / name).is_file(), name
    assert (trial / ".git").is_dir()
    capsys.readouterr()
    assert _check(trial) == 0
    assert "zgodne ze szkieletem" in capsys.readouterr().out


def test_trial_is_created_with_one_commit_on_main(trial: Path) -> None:
    import subprocess

    log = subprocess.run(
        ["git", "log", "--format=%s", "main"],
        cwd=trial,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split("\n")
    assert log[:-1] == ["Szkielet repozytorium z szablonu"]


def test_manual_gate_workflow_change_fails_check(trial: Path, capsys) -> None:
    workflow = trial / GATE
    workflow.write_text(workflow.read_text("utf-8").replace("gate:", "ci:", 1), "utf-8")
    git(trial, "commit", "-aqm", "ręczna zmiana")
    capsys.readouterr()
    assert _check(trial) == 1
    assert f"szablon: plik {GATE} różni się od szablonu" in capsys.readouterr().out


def test_backend_directory_fails_check(trial: Path, capsys) -> None:
    (trial / "backend").mkdir()
    (trial / "backend" / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(trial, "add", "-A")
    git(trial, "commit", "-qm", "backend")
    capsys.readouterr()
    assert _check(trial) == 1
    assert "katalog `backend/` na najwyższym poziomie jest niedozwolony" in capsys.readouterr().out


def test_nonempty_directory_and_unknown_id_are_refused(tmp_path: Path, capsys) -> None:
    (tmp_path / "plik").write_text("x", encoding="utf-8")
    assert _create(tmp_path) == 2
    assert _create(tmp_path / "nowy", identifier="nieznany") == 2
    err = capsys.readouterr().err
    assert "nie jest pusty" in err
    assert "nie ma wpisu w rejestrze" in err


def _fake_gh(directory: Path, log: Path) -> None:
    script = directory / "gh"
    script.write_text(f'#!/bin/sh\necho "$@" >> {log}\n', encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)


def test_registered_repository_is_created_on_github(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bin_dir, log = tmp_path / "bin", tmp_path / "gh.log"
    bin_dir.mkdir()
    _fake_gh(bin_dir, log)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    assert _create(tmp_path / "nexus-mail", identifier="mail") == 0
    assert log.read_text("utf-8").strip() == (
        "repo create DanacoGroup/nexus-mail --private --source . --remote origin --push"
    )
    assert _check(tmp_path / "nexus-mail") == 0


def test_trial_and_no_remote_never_call_github(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bin_dir, log = tmp_path / "bin", tmp_path / "gh.log"
    bin_dir.mkdir()
    _fake_gh(bin_dir, log)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    assert _create(tmp_path / "a") == 0
    assert _create(tmp_path / "b", "--no-remote", identifier="chat") == 0
    assert not log.exists()


def test_failing_github_reports_the_step(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "gh").write_text("#!/bin/sh\necho brak uprawnień >&2\nexit 1\n", encoding="utf-8")
    (bin_dir / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    assert _create(tmp_path / "x", identifier="video") == 2
    assert "gh repo create nie powiodło się: brak uprawnień" in capsys.readouterr().err


def test_default_platform_commit_comes_from_origin_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from nexus_releases.repository import create

    monkeypatch.setattr(create, "PLATFORM_ROOT", tmp_path)
    git(tmp_path, "init", "-q", "-b", "main")
    with pytest.raises(create.BladUzycia, match="--platform-sha"):
        create.default_platform_sha()


def test_default_platform_commit_is_the_origin_main_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import subprocess

    from nexus_releases.repository import create

    monkeypatch.setattr(create, "PLATFORM_ROOT", tmp_path)
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "commit", "-q", "--allow-empty", "-m", "start")
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert create.default_platform_sha() == head
