# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/frames/test_environment.py
# Responsibility:   Implements test_environment.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import re
import stat
from pathlib import Path

import pytest
from nexus_media.frames import (
    ChromeVersionMismatch,
    FrameRenderRequest,
    RenderEnvironmentError,
    frame_digest,
    frame_digests,
    pinned_chrome_version,
    render_frames,
)
from nexus_media.frames.chrome import find_program, verify_chrome
from nexus_media.frames.render import _error_text


def make_script(path: Path, body: str) -> str:
    path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return str(path)


def make_request(tmp_path: Path) -> FrameRenderRequest:
    return FrameRenderRequest(
        page_url="file:///nieistnieje.html", output_dir=tmp_path / "klatki", width=320, height=180
    )


def test_pinned_version_has_four_numeric_parts() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+\.\d+", pinned_chrome_version())


def test_verify_chrome_accepts_pinned_version(tmp_path: Path) -> None:
    chrome = make_script(
        tmp_path / "chrome", f"echo 'Google Chrome for Testing {pinned_chrome_version()}'"
    )
    assert verify_chrome(chrome) == pinned_chrome_version()


def test_verify_chrome_rejects_other_version(tmp_path: Path) -> None:
    chrome = make_script(tmp_path / "chrome", "echo 'Google Chrome for Testing 1.2.3.4'")
    with pytest.raises(ChromeVersionMismatch, match="1.2.3.4"):
        verify_chrome(chrome)


def test_verify_chrome_rejects_unreadable_version(tmp_path: Path) -> None:
    chrome = make_script(tmp_path / "chrome", "echo bez-wersji")
    with pytest.raises(RenderEnvironmentError):
        verify_chrome(chrome)


def test_find_program_prefers_environment_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    program = make_script(tmp_path / "program", "true")
    monkeypatch.setenv("DANACO_NEXUS_2_TEST_PROGRAM", program)
    assert find_program("DANACO_NEXUS_2_TEST_PROGRAM", "program-ktorego-nie-ma") == program


def test_find_program_reports_missing_program(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DANACO_NEXUS_2_TEST_PROGRAM", raising=False)
    with pytest.raises(RenderEnvironmentError, match="DANACO_NEXUS_2_TEST_PROGRAM"):
        find_program("DANACO_NEXUS_2_TEST_PROGRAM", "program-ktorego-nie-ma")


def test_render_fails_on_chrome_version_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    chrome = make_script(tmp_path / "chrome", "echo 'Google Chrome for Testing 9.9.9.9'")
    monkeypatch.setenv("DANACO_NEXUS_2_CHROME_PATH", chrome)
    with pytest.raises(ChromeVersionMismatch):
        render_frames(make_request(tmp_path))


def test_render_rejects_output_path_that_is_a_file(tmp_path: Path) -> None:
    occupied = tmp_path / "klatki"
    occupied.write_text("plik", encoding="utf-8")
    with pytest.raises(RenderEnvironmentError):
        render_frames(make_request(tmp_path))


@pytest.mark.parametrize(
    "changes",
    [
        {"width": 0},
        {"height": -1},
        {"fps": 0},
        {"workers": 0},
        {"page_url": ""},
        {"end_seconds": 0},
    ],
)
def test_request_rejects_invalid_values(tmp_path: Path, changes: dict[str, object]) -> None:
    values: dict[str, object] = {
        "page_url": "file:///a.html",
        "output_dir": tmp_path,
        "width": 10,
        "height": 10,
    }
    values.update(changes)
    with pytest.raises(ValueError):
        FrameRenderRequest(**values)  # type: ignore[arg-type]


def test_frame_digests_hash_file_contents(tmp_path: Path) -> None:
    (tmp_path / "00000.png").write_bytes(b"a")
    (tmp_path / "00007.png").write_bytes(b"b")
    digests = frame_digests(tmp_path, [0, 7])
    assert digests[0] == frame_digest(tmp_path, 0)
    assert digests[0] != digests[7]
    assert len(digests[0]) == 64


def test_error_text_joins_page_errors() -> None:
    assert _error_text('{"errors": ["a", "b"]}\n') == "a; b"
    assert _error_text("zwykły błąd") == "zwykły błąd"
    assert _error_text("") == "Renderer zakończył się błędem."

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
