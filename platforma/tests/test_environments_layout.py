"""Katalogi aplikacji: wersje, przedsionek, produkcja, przywracanie (rozstrzygnięcia 28 i 29)."""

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
        expected = "nexus-pipeline" if directory.path.endswith("/wersje") else "root"
        assert (directory.owner, directory.group) == (expected, expected)


def test_apply_creates_directories_and_is_idempotent(tmp_path: Path, own_ids: None) -> None:
    for application in layout.APPLICATIONS:
        (tmp_path / application).mkdir()
    assert len(layout.apply_layout(tmp_path)) == len(layout.DIRECTORIES)
    mode = stat.S_IMODE((tmp_path / "nexus-home" / "przedsionek" / "dane").stat().st_mode)
    assert mode == 0o755
    assert layout.apply_layout(tmp_path) == []


def test_apply_tightens_mode_of_existing_directory(tmp_path: Path, own_ids: None) -> None:
    for application in layout.APPLICATIONS:
        (tmp_path / application).mkdir()
    (tmp_path / "nexus-home" / "przedsionek" / "dane" / "postgres").mkdir(parents=True)
    (tmp_path / "nexus-home" / "przedsionek").chmod(0o2775)
    layout.apply_layout(tmp_path)
    assert stat.S_IMODE((tmp_path / "nexus-home" / "przedsionek").stat().st_mode) == 0o755
    assert (tmp_path / "nexus-home" / "przedsionek" / "dane" / "postgres").is_dir()


def test_command_without_execute_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert install.main(["environments", "--korzen", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert "nexus-home/przedsionek root:root 0755" in output
    assert "nexus-home/wersje nexus-pipeline:nexus-pipeline 0755" in output
    assert not (tmp_path / "nexus-home").exists()


@pytest.mark.skipif(os.geteuid() == 0, reason="test dla konta bez uprawnień roota")
def test_command_with_execute_requires_root(tmp_path: Path) -> None:
    assert install.main(["environments", "--korzen", str(tmp_path), "--wykonaj"]) == 1
