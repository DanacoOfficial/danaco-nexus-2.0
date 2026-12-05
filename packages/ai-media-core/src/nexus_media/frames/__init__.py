# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/frames/__init__.py
# Responsibility:   Implements __init__.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Render klatek strony HTML przez bezgłowy Chrome (protokół __gotowe/__seek/__plan)."""

from .chrome import pinned_chrome_version
from .digests import frame_digest, frame_digests
from .errors import (
    ChromeVersionMismatch,
    FrameRenderError,
    PageProtocolError,
    RenderEnvironmentError,
)
from .render import FrameRenderRequest, FrameRenderResult, read_page_plan, render_frames

__all__ = [
    "ChromeVersionMismatch",
    "FrameRenderError",
    "FrameRenderRequest",
    "FrameRenderResult",
    "PageProtocolError",
    "RenderEnvironmentError",
    "frame_digest",
    "frame_digests",
    "pinned_chrome_version",
    "read_page_plan",
    "render_frames",
]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
