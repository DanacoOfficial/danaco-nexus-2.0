# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Instalacja `nexus-releases` i nakładki utwardzającej (bez zapisu do /usr/local)."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from server import install
from server.errors import BladInstalacji
from server.pipeline import seal, tool_install


def _paths(tmp_path: Path) -> tool_install.Paths:
    source = tmp_path / "pub-source"
    source.write_text("PUBLICZNY\n")
    return tool_install.Paths(
        venv=tmp_path / "tool" / "venv",
        launcher=tmp_path / "bin" / "nexus-releases",
        overlay=tmp_path / "sbin" / "danaco-nexus-releases-seal",
        public_key_source=source,
        public_key_target=tmp_path / "keys" / "release-signing.pub",
    )


def _fake_run(commands: list[list[str]], with_wheel: bool = True):
    def run(command: list[str], directory: Path) -> None:
        commands.append(command)
        if command[:2] == ["uv", "build"] and with_wheel:
            (
                Path(command[command.index("--out-dir") + 1])
                / "nexus_platform-0.0.0-py3-none-any.whl"
            ).write_text("")

    return run


def test_install_writes_launcher_overlay_and_public_key(tmp_path: Path) -> None:
    paths, commands = _paths(tmp_path), []
    written = tool_install.install(paths, _fake_run(commands))
    assert written == [paths.launcher, paths.overlay, paths.public_key_target]
    assert paths.launcher.read_text() == f'#!/bin/sh\nexec {paths.venv}/bin/nexus-releases "$@"\n'
    overlay = paths.overlay.read_text()
    assert overlay.startswith("#!/usr/bin/python3 -I\n")
    assert overlay.endswith(Path(seal.__file__).read_text())
    assert stat.S_IMODE(paths.overlay.stat().st_mode) == 0o755
    assert stat.S_IMODE(paths.public_key_target.stat().st_mode) == 0o644
    assert [command[0:2] for command in commands] == [
        ["uv", "build"],
        ["uv", "venv"],
        ["uv", "pip"],
    ]


def test_install_fails_without_wheel(tmp_path: Path) -> None:
    with pytest.raises(BladInstalacji, match="koła"):
        tool_install.install(_paths(tmp_path), _fake_run([], with_wheel=False))


def test_install_replaces_existing_environment(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    (paths.venv / "stare").mkdir(parents=True)
    tool_install.install(paths, _fake_run([]))
    assert not (paths.venv / "stare").exists()


def test_dry_run_command_changes_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    assert install.main(["tool"]) == 0
    assert "bez --wykonaj nic nie zmieniono" in capsys.readouterr().out
