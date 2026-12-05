# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/timeline/shots.py
# Responsibility:   Implements shots.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odwzorowanie ujęć edytora montażu (zdjęcia i klipy po kolei) na elementy osi czasu."""

from dataclasses import dataclass
from math import log10
from typing import Literal

from .model import (
    SCHEMA_VERSION,
    AudioSettings,
    CameraMove,
    Canvas,
    ClipSource,
    Effects,
    Item,
    LibraryItemSource,
    TextSource,
    Timeline,
    Track,
    TrackKind,
    Transition,
    VoiceLineSource,
)

Aspect = Literal["16:9", "9:16", "1:1", "4:5"]

CANVAS_SIZE_BY_ASPECT: dict[Aspect, tuple[int, int]] = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
}
DEFAULT_FPS = 30
DEFAULT_TRANSITION_MS = 500
DEFAULT_TITLE_MS = 3000
MUSIC_FADE_OUT_MS = 1000
# Podkład schodzi pod lektora do 35% głośności, jak w dotychczasowym montażu.
VOICE_DUCK_DB = round(20 * log10(0.35), 1)

VIDEO_TRACK_ID = "video"
TITLE_TRACK_ID = "title"
CAPTION_TRACK_ID = "captions"
VOICE_TRACK_ID = "voice"
MUSIC_TRACK_ID = "music"


@dataclass(frozen=True)
class Shot:
    """Klasa opisuje ujęcie: plik z Nexus Cloud pokazywany przez `seconds` sekund."""

    clip_id: str
    seconds: float
    caption: str = ""
    camera: CameraMove = CameraMove.NONE
    narration: str = ""


def _milliseconds(shot: Shot, index: int) -> int:
    duration = round(shot.seconds * 1000)
    if duration < 1:
        raise ValueError(f"Ujęcie {index + 1} musi trwać dłużej niż 0 sekund.")
    return duration


def _transition_ms(requested: int, previous_ms: int, current_ms: int) -> int:
    return min(requested, previous_ms // 2, current_ms // 2)


def _video_items(shots: list[Shot], transition: str | None, transition_ms: int) -> list[Item]:
    items: list[Item] = []
    end_ms = 0
    previous_ms = 0
    for index, shot in enumerate(shots):
        duration = _milliseconds(shot, index)
        overlap = (
            _transition_ms(transition_ms, previous_ms, duration) if transition and index else 0
        )
        effects = Effects(
            camera=shot.camera,
            transition_in=Transition(id=transition, duration_ms=overlap)
            if transition and overlap
            else None,
        )
        items.append(
            Item(
                id=f"shot-{index + 1}",
                track=VIDEO_TRACK_ID,
                start_ms=max(0, end_ms - overlap),
                duration_ms=duration,
                source=ClipSource(kind="clip", clip_id=shot.clip_id),
                effects=effects,
            )
        )
        end_ms = items[-1].end_ms
        previous_ms = duration
    return items


def _caption_items(shots: list[Shot], video: list[Item]) -> list[Item]:
    return [
        Item(
            id=f"caption-{index + 1}",
            track=CAPTION_TRACK_ID,
            start_ms=item.start_ms,
            duration_ms=item.duration_ms,
            source=TextSource(kind="text", text=shot.caption.strip()),
        )
        for index, (shot, item) in enumerate(zip(shots, video, strict=True))
        if shot.caption.strip()
    ]


def _voice_items(shots: list[Shot], video: list[Item]) -> list[Item]:
    return [
        Item(
            id=f"voice-{index + 1}",
            track=VOICE_TRACK_ID,
            start_ms=item.start_ms,
            duration_ms=item.duration_ms,
            source=VoiceLineSource(kind="voice_line", text=shot.narration.strip()),
        )
        for index, (shot, item) in enumerate(zip(shots, video, strict=True))
        if shot.narration.strip()
    ]


def _title_items(title: str, title_ms: int, video: list[Item]) -> list[Item]:
    if not title.strip():
        return []
    return [
        Item(
            id="title",
            track=TITLE_TRACK_ID,
            start_ms=0,
            duration_ms=min(title_ms, video[0].duration_ms),
            source=TextSource(kind="text", text=title.strip()),
        )
    ]


def _music_items(library_item_id: str | None, total_ms: int, has_voice: bool) -> list[Item]:
    if not library_item_id:
        return []
    return [
        Item(
            id="music",
            track=MUSIC_TRACK_ID,
            start_ms=0,
            duration_ms=total_ms,
            source=LibraryItemSource(kind="library_item", library_item_id=library_item_id),
            audio=AudioSettings(
                duck_under_voice_db=VOICE_DUCK_DB if has_voice else 0,
                fade_out_ms=min(MUSIC_FADE_OUT_MS, total_ms // 2),
            ),
        )
    ]


def shots_to_timeline(
    shots: list[Shot],
    *,
    aspect: Aspect = "16:9",
    transition: str | None = None,
    transition_ms: int = DEFAULT_TRANSITION_MS,
    title: str = "",
    title_ms: int = DEFAULT_TITLE_MS,
    music_library_item_id: str | None = None,
) -> Timeline:
    """Układa ujęcia jedno po drugim na ścieżce video, a napisy, lektora i podkład na własnych.

    Przejście nakłada kolejne ujęcia o swój czas, skrócony do połowy krótszego z sąsiadów.
    """
    if not shots:
        raise ValueError("Film musi mieć co najmniej jedno ujęcie.")
    width, height = CANVAS_SIZE_BY_ASPECT[aspect]
    video = _video_items(shots, transition, transition_ms)
    voice = _voice_items(shots, video)
    total_ms = max(item.end_ms for item in video)
    items_by_track: list[tuple[str, TrackKind, list[Item]]] = [
        (VIDEO_TRACK_ID, TrackKind.VIDEO, video),
        (TITLE_TRACK_ID, TrackKind.TEXT, _title_items(title, title_ms, video)),
        (CAPTION_TRACK_ID, TrackKind.TEXT, _caption_items(shots, video)),
        (VOICE_TRACK_ID, TrackKind.AUDIO, voice),
        (
            MUSIC_TRACK_ID,
            TrackKind.AUDIO,
            _music_items(music_library_item_id, total_ms, bool(voice)),
        ),
    ]
    used = [entry for entry in items_by_track if entry[2]]
    return Timeline(
        schema_version=SCHEMA_VERSION,
        canvas=Canvas(width=width, height=height, fps=DEFAULT_FPS),
        tracks=[Track(id=track_id, kind=kind) for track_id, kind, _ in used],
        items=[item for _, _, entries in used for item in entries],
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
