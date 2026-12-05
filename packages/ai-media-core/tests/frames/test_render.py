# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/frames/test_render.py
# Responsibility:   Implements test_render.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import struct
from collections.abc import Callable
from pathlib import Path

import pytest
from nexus_media.frames import (
    FrameRenderRequest,
    PageProtocolError,
    frame_digests,
    pinned_chrome_version,
    read_page_plan,
    render_frames,
)

pytestmark = pytest.mark.browser

PageFactory = Callable[..., str]


def png_size(path: Path) -> tuple[int, int]:
    header = path.read_bytes()[:24]
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def request_for(url: str, output: Path, **changes: object) -> FrameRenderRequest:
    values: dict[str, object] = {
        "page_url": url,
        "output_dir": output,
        "width": 320,
        "height": 180,
        "fps": 10,
        "workers": 3,
        "ready_timeout_seconds": 10,
    }
    values.update(changes)
    return FrameRenderRequest(**values)  # type: ignore[arg-type]


def test_renders_all_frames_with_ready_marker(page_factory: PageFactory, tmp_path: Path) -> None:
    output = tmp_path / "klatki"
    result = render_frames(request_for(page_factory(), output))
    assert result.frames == 10
    assert result.chrome_version == pinned_chrome_version()
    assert sorted(path.name for path in output.glob("*.png")) == [f"{i:05d}.png" for i in range(10)]
    assert png_size(output / "00000.png") == (320, 180)
    marker = json.loads((output / "ready").read_text(encoding="utf-8"))
    assert marker["frames"] == 10 and marker["fps"] == 10


def test_ready_marker_is_absent_while_rendering_fails(tmp_path: Path) -> None:
    output = tmp_path / "klatki"
    output.mkdir()
    (output / "ready").write_text("{}", encoding="utf-8")
    page = tmp_path / "pusta.html"
    page.write_text("<!doctype html><title>x</title>", encoding="utf-8")
    with pytest.raises(PageProtocolError):
        render_frames(request_for(page.as_uri(), output, ready_timeout_seconds=1))
    assert not (output / "ready").exists()


def test_same_page_gives_identical_frames(page_factory: PageFactory, tmp_path: Path) -> None:
    url = page_factory()
    first = tmp_path / "pierwszy"
    second = tmp_path / "drugi"
    render_frames(request_for(url, first, workers=2))
    render_frames(request_for(url, second, workers=5))
    assert frame_digests(first, range(10)) == frame_digests(second, range(10))
    assert len(set(frame_digests(first, range(10)).values())) == 10


def test_range_renders_only_requested_frames(page_factory: PageFactory, tmp_path: Path) -> None:
    output = tmp_path / "klatki"
    result = render_frames(
        request_for(page_factory(duration_ms=2000), output, start_seconds=0.5, end_seconds=1.0)
    )
    assert result.frames == 5 and result.first_frame == 5
    assert sorted(path.name for path in output.glob("*.png")) == [
        f"{i:05d}.png" for i in range(5, 10)
    ]


def test_device_scale_multiplies_frame_size(page_factory: PageFactory, tmp_path: Path) -> None:
    output = tmp_path / "klatki"
    render_frames(request_for(page_factory(duration_ms=200), output, device_scale=2.0))
    assert png_size(output / "00000.png") == (640, 360)


def test_reads_page_plan(page_factory: PageFactory, tmp_path: Path) -> None:
    plan = read_page_plan(request_for(page_factory(duration_ms=1500), tmp_path / "x"))
    assert plan == {"title": "Strona testowa", "scenes": [{"name": "ruch", "ms": 1500}]}


def test_page_without_scene_duration_is_rejected(tmp_path: Path) -> None:
    page = tmp_path / "bez-czasu.html"
    page.write_text(
        "<!doctype html><title>x</title><script>window.__gotowe = true;</script>", encoding="utf-8"
    )
    with pytest.raises(PageProtocolError, match="__scena.czas"):
        render_frames(request_for(page.as_uri(), tmp_path / "klatki"))


def test_page_script_error_fails_render(tmp_path: Path) -> None:
    page = tmp_path / "blad.html"
    page.write_text(
        "<!doctype html><title>x</title><script>window.__scena={czas:1000};"
        "window.__seek=()=>{throw new Error('zepsuta scena')};window.__gotowe=true;</script>",
        encoding="utf-8",
    )
    with pytest.raises(PageProtocolError, match="zepsuta scena"):
        render_frames(request_for(page.as_uri(), tmp_path / "klatki"))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
