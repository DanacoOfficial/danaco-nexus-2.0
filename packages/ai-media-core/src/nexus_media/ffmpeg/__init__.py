# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/__init__.py
# Responsibility:   Implements __init__.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Graf montażu ffmpeg: budowa z osi czasu, przejścia, presety kodowania i głośność."""

from .commands import FfmpegCommand, encode_command, measure_command
from .graph import build_montage
from .graph_types import (
    CAPTION_STYLE,
    TITLE_STYLE,
    MediaFile,
    MontageError,
    MontageOptions,
    MontagePlan,
    TextStyle,
)
from .loudness import LoudnessError, LoudnessMeasurement, LoudnessTarget
from .presets import PRESETS, EncodingPreset, get_preset
from .render import render_montage
from .transitions import (
    BUILTIN_TRANSITIONS,
    CustomTransition,
    TransitionCatalog,
    UnknownTransition,
    load_custom_transitions,
    parse_custom_transitions,
)

__all__ = [
    "BUILTIN_TRANSITIONS",
    "CAPTION_STYLE",
    "PRESETS",
    "TITLE_STYLE",
    "CustomTransition",
    "EncodingPreset",
    "FfmpegCommand",
    "LoudnessError",
    "LoudnessMeasurement",
    "LoudnessTarget",
    "MediaFile",
    "MontageError",
    "MontageOptions",
    "MontagePlan",
    "TextStyle",
    "TransitionCatalog",
    "UnknownTransition",
    "build_montage",
    "encode_command",
    "get_preset",
    "load_custom_transitions",
    "measure_command",
    "parse_custom_transitions",
    "render_montage",
]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
