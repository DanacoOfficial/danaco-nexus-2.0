# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/frames/test_performance.py
# Responsibility:   Implements test_performance.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import time
from collections.abc import Callable
from pathlib import Path

import pytest
from nexus_media.frames import FrameRenderRequest, frame_digests, render_frames

pytestmark = pytest.mark.browser

PageFactory = Callable[..., str]

FRAME_COUNT = 900
RENDER_TIME_LIMIT_SECONDS = 240


def render_full_hd(url: str, output: Path) -> float:
    request = FrameRenderRequest(
        page_url=url, output_dir=output, width=1920, height=1080, fps=30, workers=6
    )
    started = time.monotonic()
    result = render_frames(request)
    elapsed = time.monotonic() - started
    assert result.frames == FRAME_COUNT
    return elapsed


def test_900_frames_1080p_are_identical_between_runs_and_fast_enough(
    page_factory: PageFactory, tmp_path: Path
) -> None:
    url = page_factory(1920, 1080, 30000)
    first, second = tmp_path / "pierwszy", tmp_path / "drugi"
    assert render_full_hd(url, first) <= RENDER_TIME_LIMIT_SECONDS
    assert render_full_hd(url, second) <= RENDER_TIME_LIMIT_SECONDS
    checked = [0, 450, 899]
    assert frame_digests(first, checked) == frame_digests(second, checked)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
