# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/repository/test_cli.py
# Responsibility:   Implements test_cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenia `nexus-releases repository create|check` na repozytorium próbnym."""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest

from nexus_releases.cli import main

from .factory import IDENTITY, git

NPMRC = ".npmrc"
README = "# nexus-brand\n\nAplikacja w układzie danaco-nexus-2.0.\n"


@pytest.fixture(autouse=True)
def git_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)


def _create(directory: Path, *extra: str, identifier: str = "trial") -> int:
    return main(["repository", "create", identifier, "--directory", str(directory), *extra])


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
    assert _log(trial) == ["Szkielet repozytorium z szablonu"]


def test_manual_managed_file_change_fails_check(trial: Path, capsys) -> None:
    npmrc = trial / NPMRC
    npmrc.write_text(npmrc.read_text("utf-8").replace("npm-registry.example.test", "other-registry.example.test"), "utf-8")
    git(trial, "commit", "-aqm", "ręczna zmiana")
    capsys.readouterr()
    assert _check(trial) == 1
    assert f"szablon: plik {NPMRC} różni się od szablonu" in capsys.readouterr().out


def test_created_repository_has_no_github_actions(trial: Path) -> None:
    assert not (trial / ".github").exists()


def test_backend_directory_fails_check(trial: Path, capsys) -> None:
    (trial / "backend").mkdir()
    (trial / "backend" / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(trial, "add", "-A")
    git(trial, "commit", "-qm", "backend")
    capsys.readouterr()
    assert _check(trial) == 1
    assert "katalog `backend/` na najwyższym poziomie jest niedozwolony" in capsys.readouterr().out


def _log(directory: Path) -> list[str]:
    return subprocess.run(
        ["git", "log", "--format=%s", "main"],
        cwd=directory,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()


def _code_with_readme(directory: Path) -> Path:
    """`kod/` aplikacji w stanie przed pierwszym krokiem: repozytorium z samym README."""
    directory.mkdir()
    (directory / "README.md").write_text(README, encoding="utf-8")
    git(directory, "init", "-q", "-b", "main")
    git(directory, "add", "README.md")
    git(directory, "commit", "-qm", "układ katalogów")
    return directory


def test_existing_code_with_readme_gets_missing_skeleton_files(tmp_path: Path, capsys) -> None:
    directory = _code_with_readme(tmp_path / "kod")
    assert _create(directory) == 0
    output = capsys.readouterr().out
    assert "dopisano: README.md" not in output
    assert "dopisano: nexus-release.toml" in output and "dopisano: uv.lock" in output
    assert (directory / "README.md").read_text(encoding="utf-8") == README
    for name in ("uv.lock", "pnpm-lock.yaml", "nexus-release.toml", "apps/README.md"):
        assert (directory / name).is_file(), name
    assert _log(directory) == ["Szkielet repozytorium z szablonu", "układ katalogów"]
    assert _check(directory) == 0


def test_existing_files_are_not_overwritten(tmp_path: Path) -> None:
    directory = _code_with_readme(tmp_path / "kod")
    own = {"apps/README.md": "# apps\n", "apps/web/index.ts": "export {};\n"}
    for name, text in own.items():
        (directory / name).parent.mkdir(parents=True, exist_ok=True)
        (directory / name).write_text(text, encoding="utf-8")
    assert _create(directory) == 0
    for name, text in own.items():
        assert (directory / name).read_text(encoding="utf-8") == text, name
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=directory, capture_output=True, text=True, check=True
    ).stdout
    # Pliki kodu spoza szkieletu nie trafiają do commita szkieletu.
    assert status.splitlines() == ["?? apps/"]


def test_directory_without_git_is_initialised(tmp_path: Path) -> None:
    directory = tmp_path / "kod"
    directory.mkdir()
    (directory / "README.md").write_text(README, encoding="utf-8")
    assert _create(directory) == 0
    assert (directory / ".git").is_dir()
    assert _log(directory) == ["Szkielet repozytorium z szablonu"]
    assert (directory / "README.md").read_text(encoding="utf-8") == README


def test_complete_repository_is_left_unchanged(trial: Path, capsys) -> None:
    capsys.readouterr()
    assert _create(trial) == 0
    assert "dopisano" not in capsys.readouterr().out
    assert _log(trial) == ["Szkielet repozytorium z szablonu"]


def test_file_in_place_of_directory_and_unknown_id_are_refused(tmp_path: Path, capsys) -> None:
    (tmp_path / "plik").write_text("x", encoding="utf-8")
    assert _create(tmp_path / "plik") == 2
    assert _create(tmp_path / "nowy", identifier="nieznany") == 2
    err = capsys.readouterr().err
    assert "nie jest katalogiem" in err
    assert "nie ma wpisu w rejestrze" in err


def test_registered_repository_is_created_without_github(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bin_dir, log = tmp_path / "bin", tmp_path / "gh.log"
    bin_dir.mkdir()
    script = bin_dir / "gh"
    script.write_text(f'#!/bin/sh\necho "$@" >> {log}\n', encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    directory = tmp_path / "nexus-mail"
    assert _create(directory, identifier="mail") == 0
    assert not log.exists()
    remotes = subprocess.run(
        ["git", "remote"], cwd=directory, capture_output=True, text=True, check=True
    ).stdout
    assert remotes == ""
    assert _check(directory) == 0


def test_no_remote_option_is_gone(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        _create(tmp_path / "a", "--no-remote")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
