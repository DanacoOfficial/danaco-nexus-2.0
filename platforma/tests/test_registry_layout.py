# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Katalogi rejestru wydań i potoku, dziennik zdarzeń i opisy katalogów (krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki”)."""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest

from server import install
from server.errors import BladInstalacji
from server.pipeline import registry_layout as layout


@pytest.fixture
def own_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    """Konta potoku zastąpione kontem uruchamiającym test: chown nie jest wtedy potrzebny."""
    monkeypatch.setattr(layout, "_owner_id", lambda name: os.getuid())
    monkeypatch.setattr(layout, "_group_id", lambda name: os.getgid())


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """Korzeń projektu z katalogami nadrzędnymi, które istnieją już przed krokiem."""
    for parent in ("wydania", "rejestry"):
        (tmp_path / "environments" / "pipeline" / parent).mkdir(parents=True)
    return tmp_path


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def test_intake_permissions_follow_architecture() -> None:
    by_path = {d.path: d for d in layout.DIRECTORIES}
    for name in ("work", "ready"):
        directory = by_path[f"environments/pipeline/wydania/incoming/{name}"]
        assert (directory.owner, directory.group, directory.mode) == (
            "danaco-nexus-pipeline",
            "danaco-nexus-intake",
            0o2770,
        )
    incoming = by_path["environments/pipeline/wydania/incoming"]
    assert (incoming.owner, incoming.group, incoming.mode) == ("root", "danaco-nexus-intake", 0o750)
    assert by_path["environments/pipeline/rejestry/npm"].mode == 0o750
    assert by_path["environments/pipeline/wydania/log"].mode == 0o750
    assert by_path["environments/pipeline/locks"].owner == "danaco-nexus-pipeline"


def test_parent_directory_precedes_child_within_managed_paths() -> None:
    paths = [d.path for d in layout.DIRECTORIES]
    for index, path in enumerate(paths):
        parent = str(Path(path).parent)
        managed_parents = [p for p in paths if p == parent]
        assert not managed_parents or parent in paths[:index]


def test_apply_creates_directories_with_mode_and_is_idempotent(
    tmp_path: Path, own_ids: None, root: Path
) -> None:
    assert len(layout.apply_directories(tmp_path)) == len(layout.DIRECTORIES)
    assert _mode(tmp_path / "environments/pipeline/wydania/incoming/ready") == 0o2770
    assert _mode(tmp_path / "environments/pipeline/wydania/incoming") == 0o750
    assert (tmp_path / "environments/pipeline/locks").is_dir()
    assert layout.apply_directories(tmp_path) == []


def test_apply_fixes_changed_mode(tmp_path: Path, own_ids: None, root: Path) -> None:
    layout.apply_directories(tmp_path)
    (tmp_path / "environments/pipeline/wydania/incoming/work").chmod(0o777)
    assert layout.apply_directories(tmp_path) == ["environments/pipeline/wydania/incoming/work"]
    assert _mode(tmp_path / "environments/pipeline/wydania/incoming/work") == 0o2770


def test_apply_changes_owner_through_chown(
    tmp_path: Path, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(layout, "_owner_id", lambda name: os.getuid() + 1)
    monkeypatch.setattr(layout, "_group_id", lambda name: os.getgid() + 1)
    calls: list[tuple[Path, int, int]] = []
    layout.apply_directories(tmp_path, lambda p, u, g: calls.append((p, u, g)))
    assert len(calls) == len(layout.DIRECTORIES)
    assert calls[0][1:] == (os.getuid() + 1, os.getgid() + 1)


def test_apply_removes_inherited_acl(tmp_path: Path, own_ids: None, root: Path) -> None:
    subprocess.run(
        ["setfacl", "-d", "-m", "g:root:rwx", str(tmp_path / "environments" / "pipeline" / "wydania")],
        check=True,
    )
    layout.apply_directories(tmp_path)
    acl = subprocess.run(
        ["getfacl", "--omit-header", str(tmp_path / "environments/pipeline/wydania/incoming/work")],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "group:root" not in acl and "default:" not in acl


def test_missing_pipeline_account_aborts_with_hint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("pwd.getpwnam", lambda name: (_ for _ in ()).throw(KeyError(name)))
    with pytest.raises(BladInstalacji, match="install potok"):
        layout.apply_directories(tmp_path)


def test_docs_have_required_sections_and_are_written_once(tmp_path: Path) -> None:
    for name in layout.DOCUMENTED_DIRS:
        content = (layout.DOCS_DIR / f"{name}.md").read_text(encoding="utf-8")
        for section in ("## Cel", "## Kto korzysta", "## Wykaz", "## Sprzątanie"):
            assert section in content, name
        assert "Plik/katalog | Rola | Kto tworzy | Trwały" in content
    assert len(layout.write_docs(tmp_path)) == len(layout.DOCUMENTED_DIRS)
    assert _mode(tmp_path / "environments/pipeline/wydania/incoming/README.md") == 0o644
    assert layout.write_docs(tmp_path) == []


def test_events_log_sets_append_only_once(
    tmp_path: Path, own_ids: None, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    layout.apply_directories(tmp_path)
    calls: list[list[str]] = []
    state = {"a": False}

    def run(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        if command[0].endswith("chattr"):
            state["a"] = True
        flags = "-----a--------" if state["a"] else "--------------"
        return subprocess.CompletedProcess(command, 0, stdout=f"{flags} file\n")

    monkeypatch.setattr(subprocess, "run", run)
    assert layout.create_events_log(tmp_path) is True
    assert _mode(tmp_path / "environments/pipeline/wydania/log/events.jsonl") == 0o640
    assert any(c[:2] == ["/usr/bin/chattr", "+a"] for c in calls)
    assert layout.create_events_log(tmp_path) is False
    assert sum(c[0].endswith("chattr") for c in calls) == 1


def test_registry_command_without_execute_prints_plan(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert install.main(["registry", "--korzen", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert (
        f"{tmp_path}/environments/pipeline/wydania/incoming/ready danaco-nexus-pipeline:danaco-nexus-intake 2770"
        in output
    )
    assert "jednostka danaco-nexus-2-releases-intake.path" in output
    assert "bez --wykonaj nic nie zmieniono" in output
    assert not (tmp_path / "environments" / "pipeline" / "wydania").exists()


def test_registry_command_with_execute_requires_root(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("os.geteuid", lambda: 1000)
    assert install.main(["registry", "--wykonaj"]) == 1
    assert "wymaga uprawnień roota" in capsys.readouterr().err
