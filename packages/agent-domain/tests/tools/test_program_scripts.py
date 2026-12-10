# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/tools/test_program_scripts.py
# Responsibility:   Implements test_program_scripts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Kontrola skryptów ``run_program``: programy wołane w skryptach powłoki wymagają opisu."""

from __future__ import annotations

import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

from nexus_agent.tools import program_scripts as scripts
from nexus_agent.tools.base import ToolError
from nexus_agent.tools.program_input import StartInput


@pytest.mark.parametrize(
    ("script", "expected"),
    [
        ("ffmpeg -i a.mp4 b.mp3", {"ffmpeg"}),
        ("cd x && magick a.png b.jpg; echo ok", {"cd", "magick", "echo"}),
        ("A=1 B=2 sox in.wav out.wav", {"sox"}),
        ("timeout 60 ffmpeg -i a b", {"timeout", "ffmpeg"}),
        ("xvfb-run -a -s '-screen 0 1x1x24' krita --export a", {"xvfb-run", "krita"}),
        ("env -u DISPLAY QT_QPA_PLATFORM=xcb scribus -g", {"env", "scribus"}),
        ("/usr/bin/gs -q", {"gs"}),
        ("bash -c 'inkscape a.svg | potrace'", {"bash", "inkscape", "potrace"}),
        ("if true; then blender -b; fi", {"true", "blender"}),
        ("echo a # komentarz\nlilypond nuty.ly", {"echo", "lilypond"}),
        ("convert a \\\n  b && pdfcpu x", {"convert", "pdfcpu"}),
        ("cat <<EOF\nit's\nEOF\nqpdf x", {"cat", "it's", "EOF", "qpdf"}),
        ("( sox a b ) & wait", {"sox", "wait"}),
    ],
)
def test_script_commands(script: str, expected: set[str]) -> None:
    assert scripts.script_commands(script) == expected


@pytest.fixture
def programs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    tools = tmp_path / "bin"
    tools.mkdir()
    registry = {}
    for name in ("ffmpeg", "magick", "bash", "inkscape"):
        (tools / name).write_text("", encoding="utf-8")
        registry[name] = {"polecenie": name, "sciezka": str(tools / name)}
    registry["Sox"] = {"polecenie": "Sox", "sciezka": str(tools / "sox")}
    monkeypatch.setattr(scripts.program_catalog, "agent_programs", lambda: registry)
    return tools


def _input(
    command: str,
    arguments: list[str] | None = None,
    files: dict[str, str] | None = None,
) -> StartInput:
    return StartInput(
        command=command, arguments=arguments or [], text_files=files or {}
    )


def test_call_programs_by_name_path_and_script(programs: Path) -> None:
    assert scripts.call_programs(_input("ffmpeg"), str(programs / "ffmpeg")) == {
        "ffmpeg"
    }
    assert scripts.call_programs(
        _input(str(programs / "magick")), str(programs / "magick")
    ) == {"magick"}
    assert scripts.call_programs(_input("/opt/x/magick"), "/opt/x/magick") == {"magick"}
    assert scripts.call_programs(_input("unknown"), "/usr/bin/unknown") == set()
    script = _input("bash", ["-c", "ls && ffmpeg -i a b && Sox a b"])
    assert scripts.call_programs(script, str(programs / "bash")) == {
        "bash",
        "ffmpeg",
        "Sox",
    }


def test_shell_script_files_are_checked(programs: Path) -> None:
    files = {
        "build.sh": "magick a b\n",
        "run": "#!/usr/bin/env bash\ninkscape a.svg\n",
        "data.txt": "ffmpeg is just text\n",
        "steps": "ffmpeg -i a b\n",
    }
    assert scripts.call_programs(_input("bash", ["build.sh"], files), "") == {
        "bash",
        "magick",
        "inkscape",
    }
    assert scripts.call_programs(_input("bash", ["steps"], files), "") >= {"ffmpeg"}
    assert scripts.call_programs(_input("magick", ["build.sh"], files), "") == {
        "magick"
    }


def test_require_description(programs: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run = uuid.uuid4()
    known: set[str] = {"bash"}
    monkeypatch.setattr(
        scripts, "described", lambda run_id: known if run_id == run else set()
    )
    ctx = SimpleNamespace(run_id=run)
    args = _input("bash", ["-c", "magick a b; ffmpeg -i a b"])
    with pytest.raises(
        ToolError,
        match=r"program_instrukcja\(name='ffmpeg'\), program_instrukcja\(name='magick'\)",
    ):
        scripts._require_description(ctx, args, "")  # type: ignore[arg-type]
    known |= {"ffmpeg", "magick"}
    scripts._require_description(ctx, args, "")  # type: ignore[arg-type]


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
