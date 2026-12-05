# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/timeline/model.py
# Responsibility:   Implements model.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Model osi czasu projektu wideo lub audio (wersja schematu 1)."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

SchemaVersion = Literal[1]
SCHEMA_VERSION: SchemaVersion = 1

IDENTIFIER_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$"
COLOR_PATTERN = r"^#[0-9A-Fa-f]{6}$"

MAX_TRACKS = 32
MAX_ITEMS = 5000
MAX_TIME_MS = 24 * 60 * 60 * 1000
MAX_TEXT_LENGTH = 2000
MAX_TRANSITION_MS = 10_000

Identifier = Annotated[str, Field(pattern=IDENTIFIER_PATTERN)]
TimeMs = Annotated[int, Field(ge=0, le=MAX_TIME_MS)]
DurationMs = Annotated[int, Field(gt=0, le=MAX_TIME_MS)]
Text = Annotated[str, Field(min_length=1, max_length=MAX_TEXT_LENGTH)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TrackKind(StrEnum):
    VIDEO = "video"
    OVERLAY = "overlay"
    TEXT = "text"
    AUDIO = "audio"


class CameraMove(StrEnum):
    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"
    PAN_LEFT = "pan_left"
    PAN_RIGHT = "pan_right"
    NONE = "none"


class Canvas(StrictModel):
    width: Annotated[int, Field(ge=16, le=7680)]
    height: Annotated[int, Field(ge=16, le=7680)]
    fps: Annotated[int, Field(ge=1, le=120)]
    background: Annotated[str, Field(pattern=COLOR_PATTERN)] = "#000000"


class Track(StrictModel):
    id: Identifier
    kind: TrackKind


class ClipSource(StrictModel):
    kind: Literal["clip"]
    clip_id: Identifier


class TemplateSource(StrictModel):
    kind: Literal["template"]
    template_id: Identifier
    params: dict[str, str | int | float | bool] = Field(default_factory=dict)


class TextSource(StrictModel):
    kind: Literal["text"]
    text: Text


class VoiceLineSource(StrictModel):
    kind: Literal["voice_line"]
    text: Text
    voice: Identifier | None = None


class LibraryItemSource(StrictModel):
    kind: Literal["library_item"]
    library_item_id: Identifier


Source = Annotated[
    ClipSource | TemplateSource | TextSource | VoiceLineSource | LibraryItemSource,
    Field(discriminator="kind"),
]


class Transition(StrictModel):
    id: Identifier
    duration_ms: Annotated[int, Field(gt=0, le=MAX_TRANSITION_MS)]


class Effects(StrictModel):
    camera: CameraMove = CameraMove.NONE
    transition_in: Transition | None = None


class AudioSettings(StrictModel):
    gain_db: Annotated[float, Field(ge=-60, le=24)] = 0
    duck_under_voice_db: Annotated[float, Field(ge=-60, le=0)] = 0
    fade_in_ms: Annotated[int, Field(ge=0, le=MAX_TIME_MS)] = 0
    fade_out_ms: Annotated[int, Field(ge=0, le=MAX_TIME_MS)] = 0


class Item(StrictModel):
    id: Identifier
    track: Identifier
    start_ms: TimeMs
    duration_ms: DurationMs
    source: Source
    effects: Effects = Field(default_factory=Effects)
    audio: AudioSettings = Field(default_factory=AudioSettings)

    @property
    def end_ms(self) -> int:
        return self.start_ms + self.duration_ms


class Timeline(StrictModel):
    schema_version: SchemaVersion
    canvas: Canvas
    tracks: Annotated[list[Track], Field(max_length=MAX_TRACKS)]
    items: Annotated[list[Item], Field(max_length=MAX_ITEMS)]

    @property
    def duration_ms(self) -> int:
        return max((item.end_ms for item in self.items), default=0)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
