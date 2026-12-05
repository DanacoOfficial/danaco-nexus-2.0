# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/graph_types.py
# Responsibility:   Implements graph_types.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Typy wspólne budowy grafu montażu: wejścia, opcje, plan i konstruktor grafu."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal

from .transitions import TransitionCatalog

MediaKind = Literal["image", "video", "audio"]


class MontageError(ValueError):
    """Oś czasu nie da się zamienić na graf ffmpeg."""


@dataclass(frozen=True)
class MediaFile:
    """Plik wejściowy montażu; `duration_s` jest potrzebne do klipów krótszych od ujęcia."""

    path: str
    kind: MediaKind
    duration_s: float | None = None


@dataclass(frozen=True)
class TextStyle:
    size_ratio: float
    y_ratio: float
    portrait_y_ratio: float
    color: str = "white"
    box_color: str = "black@0.45"
    fade_s: float = 0.3


CAPTION_STYLE = TextStyle(size_ratio=0.045, y_ratio=0.82, portrait_y_ratio=0.72)
TITLE_STYLE = TextStyle(size_ratio=0.08, y_ratio=0.42, portrait_y_ratio=0.38)


@dataclass(frozen=True)
class MontageOptions:
    """Klasa przechowuje parametry zależne od środowiska: krój pisma i katalog przejść."""

    font_file: str
    transitions: TransitionCatalog
    text_styles: Mapping[str, TextStyle] = field(default_factory=lambda: {"title": TITLE_STYLE})
    default_text_style: TextStyle = CAPTION_STYLE
    camera_zoom: float = 1.15
    oversample: int = 2


@dataclass(frozen=True)
class InputSpec:
    path: str
    options: tuple[str, ...] = ()

    def arguments(self) -> list[str]:
        return [*self.options, "-i", self.path]


@dataclass(frozen=True)
class MontagePlan:
    """Klasa przechowuje wynik budowy: wejścia, graf filtrów, pliki tekstowe i etykiety strumieni
    wynikowych."""

    inputs: list[InputSpec]
    graph: list[str]
    text_files: dict[str, str]
    video_label: str
    audio_label: str | None
    duration_ms: int
    fps: int
    audio_from: int

    def script(self, audio_tail: str | None = None, *, with_video: bool = True) -> str:
        """Graf jako tekst dla `-/filter_complex`; `audio_tail` dopina filtr na końcu dźwięku.

        Pomiar głośności pomija wideo, bo jego wyjście nie jest wtedy z niczym połączone.
        """
        lines = list(self.graph) if with_video else list(self.graph[self.audio_from :])
        if self.audio_label and audio_tail:
            lines.append(f"[{self.audio_label}]{audio_tail}[audio_out]")
        return ";\n".join(lines) + "\n"

    @property
    def audio_output_label(self) -> str | None:
        return None if self.audio_label is None else "audio_out"


class GraphBuilder:
    """Zbiera wejścia i linie grafu oraz nadaje unikalne etykiety."""

    def __init__(self) -> None:
        self.inputs: list[InputSpec] = []
        self.lines: list[str] = []
        self.text_files: dict[str, str] = {}
        self._counter = 0

    def add_input(self, media: MediaFile, options: tuple[str, ...] = ()) -> int:
        self.inputs.append(InputSpec(media.path, options))
        return len(self.inputs) - 1

    def label(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}{self._counter}"

    def add(self, sources: list[str], chain: str, target: str) -> str:
        head = "".join(f"[{source}]" for source in sources)
        self.lines.append(f"{head}{chain}[{target}]")
        return target

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
