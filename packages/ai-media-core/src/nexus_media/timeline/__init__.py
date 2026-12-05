# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/timeline/__init__.py
# Responsibility:   Implements __init__.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Oś czasu projektu: model, walidacja, JSON Schema i odwzorowanie ujęć."""

from .model import (
    SCHEMA_VERSION,
    AudioSettings,
    CameraMove,
    Canvas,
    ClipSource,
    Effects,
    Item,
    LibraryItemSource,
    TemplateSource,
    TextSource,
    Timeline,
    Track,
    TrackKind,
    Transition,
    VoiceLineSource,
)
from .schema import SCHEMA_ID, timeline_json_schema
from .shots import Aspect, Shot, shots_to_timeline
from .validation import Issue, TimelineInvalid, parse_timeline, validate_timeline

__all__ = [
    "SCHEMA_ID",
    "SCHEMA_VERSION",
    "Aspect",
    "AudioSettings",
    "CameraMove",
    "Canvas",
    "ClipSource",
    "Effects",
    "Issue",
    "Item",
    "LibraryItemSource",
    "Shot",
    "TemplateSource",
    "TextSource",
    "Timeline",
    "TimelineInvalid",
    "Track",
    "TrackKind",
    "Transition",
    "VoiceLineSource",
    "parse_timeline",
    "shots_to_timeline",
    "timeline_json_schema",
    "validate_timeline",
]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
