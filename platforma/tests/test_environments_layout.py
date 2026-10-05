"""Katalogi środowisk root bez zapisu dla potoku i ich opisy (krok platforma.E28)."""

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


def test_directories_are_root_owned_without_group_or_other_write() -> None:
    assert [d.path for d in layout.DIRECTORIES] == [
        "environments/production",
        "environments/test",
        "environments/staging",
    ]
    for directory in layout.DIRECTORIES:
        assert (directory.owner, directory.group, directory.mode) == ("root", "root", 0o755)
        assert directory.mode & 0o022 == 0


def test_apply_creates_directories_and_is_idempotent(tmp_path: Path, own_ids: None) -> None:
    (tmp_path / "environments").mkdir()
    assert len(layout.apply_layout(tmp_path)) == 3
    for name in layout.ENVIRONMENTS:
        mode = stat.S_IMODE((tmp_path / "environments" / name).stat().st_mode)
        assert mode == 0o755
    assert layout.apply_layout(tmp_path) == []


def test_apply_tightens_mode_of_existing_directory(tmp_path: Path, own_ids: None) -> None:
    (tmp_path / "environments" / "staging" / "shared").mkdir(parents=True)
    (tmp_path / "environments" / "staging").chmod(0o2775)
    layout.apply_layout(tmp_path)
    assert stat.S_IMODE((tmp_path / "environments" / "staging").stat().st_mode) == 0o755
    assert (tmp_path / "environments" / "staging" / "shared").is_dir()


def test_docs_follow_directory_standard(tmp_path: Path, own_ids: None) -> None:
    for name in layout.ENVIRONMENTS:
        (tmp_path / "environments" / name).mkdir(parents=True)
    assert len(layout.write_docs(tmp_path)) == 3
    assert layout.write_docs(tmp_path) == []
    for name in layout.ENVIRONMENTS:
        text = (tmp_path / "environments" / name / "README.md").read_text(encoding="utf-8")
        for section in ("## Cel", "## Kto korzysta", "## Wykaz", "## Sprzątanie"):
            assert section in text
        assert "services switch" in text


def test_command_without_execute_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert install.main(["environments", "--korzen", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert "environments/staging root:root 0755" in output
    assert not (tmp_path / "environments").exists()


@pytest.mark.skipif(os.geteuid() == 0, reason="test dla konta bez uprawnień roota")
def test_command_with_execute_requires_root(tmp_path: Path) -> None:
    assert install.main(["environments", "--korzen", str(tmp_path), "--wykonaj"]) == 1
