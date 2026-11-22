# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Katalogi aplikacji: releases (z rollback) i environments/{staging,production} (rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” oraz „Wydanie całej aplikacji”)."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from server import environments_layout as layout
from server import install
from server.pipeline import registry_layout


@pytest.fixture
def own_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry_layout, "_owner_id", lambda name: os.getuid())
    monkeypatch.setattr(registry_layout, "_group_id", lambda name: os.getgid())


def test_environment_directories_are_root_owned_and_versions_belong_to_pipeline() -> None:
    for directory in layout.DIRECTORIES:
        assert directory.mode & 0o022 == 0
        is_versions = directory.path.startswith("releases/") and directory.path.count("/") == 1
        expected = "danaco-nexus-pipeline" if is_versions else "root"
        assert (directory.owner, directory.group) == (expected, expected)


def test_apply_creates_directories_and_is_idempotent(tmp_path: Path, own_ids: None) -> None:
    assert len(layout.apply_layout(tmp_path)) == len(layout.DIRECTORIES)
    staging = tmp_path / "environments" / "staging" / "nexus-home"
    mode = stat.S_IMODE((staging / "data").stat().st_mode)
    assert mode == 0o755
    assert layout.apply_layout(tmp_path) == []


def test_apply_tightens_mode_of_existing_directory(tmp_path: Path, own_ids: None) -> None:
    staging = tmp_path / "environments" / "staging" / "nexus-home"
    (staging / "data" / "postgres").mkdir(parents=True)
    staging.chmod(0o2775)
    layout.apply_layout(tmp_path)
    assert stat.S_IMODE(staging.stat().st_mode) == 0o755
    assert (staging / "data" / "postgres").is_dir()


def test_command_without_execute_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert install.main(["environments", "--korzen", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert "environments/staging/nexus-home root:root 0755" in output
    assert "releases/nexus-home danaco-nexus-pipeline:danaco-nexus-pipeline 0755" in output
    assert not (tmp_path / "environments").exists()
    assert not (tmp_path / "releases").exists()


@pytest.mark.skipif(os.geteuid() == 0, reason="test dla konta bez uprawnień roota")
def test_command_with_execute_requires_root(tmp_path: Path) -> None:
    assert install.main(["environments", "--korzen", str(tmp_path), "--wykonaj"]) == 1
