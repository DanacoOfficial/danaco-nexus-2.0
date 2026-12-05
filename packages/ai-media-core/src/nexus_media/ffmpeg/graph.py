# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/graph.py
# Responsibility:   Implements graph.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Budowa grafu montażu `ffmpeg` z osi czasu `nexus_media.timeline`."""

from collections.abc import Callable, Mapping

from nexus_media.timeline import (
    Item,
    LibraryItemSource,
    Timeline,
    TrackKind,
    VoiceLineSource,
)

from .graph_audio import build_audio
from .graph_layers import add_layers
from .graph_types import (
    GraphBuilder,
    MediaFile,
    MontageError,
    MontageOptions,
    MontagePlan,
)
from .graph_video import build_video_track, clip_media_key


def media_key(item: Item) -> str:
    """Funkcja zwraca klucz pliku wejściowego elementu: klip i podkład według identyfikatora, lektor
    według elementu."""
    source = item.source
    if isinstance(source, VoiceLineSource):
        return item.id
    if isinstance(source, LibraryItemSource):
        return source.library_item_id
    return clip_media_key(item)


def _resolver(media: Mapping[str, MediaFile]) -> Callable[[Item], MediaFile]:
    def resolve(item: Item) -> MediaFile:
        key = media_key(item)
        try:
            return media[key]
        except KeyError:
            raise MontageError(f"Brak pliku wejściowego dla elementu {item.id} ({key}).") from None

    return resolve


def _items_of(timeline: Timeline, kinds: set[TrackKind]) -> list[Item]:
    track_ids = {track.id for track in timeline.tracks if track.kind in kinds}
    return [item for item in timeline.items if item.track in track_ids]


def build_montage(
    timeline: Timeline, media: Mapping[str, MediaFile], options: MontageOptions
) -> MontagePlan:
    """Zamienia oś czasu w plan: wejścia, graf filtrów i pliki tekstowe napisów."""
    video_items = _items_of(timeline, {TrackKind.VIDEO})
    if not video_items:
        raise MontageError("Oś czasu nie ma ujęć na ścieżce wideo.")
    if len({item.track for item in video_items}) > 1:
        raise MontageError("Montaż obsługuje jedną ścieżkę wideo.")
    resolve = _resolver(media)
    canvas = timeline.canvas
    total_ms = max(item.end_ms for item in video_items)
    builder = GraphBuilder()
    layers = [
        *_items_of(timeline, {TrackKind.OVERLAY}),
        *_items_of(timeline, {TrackKind.TEXT}),
    ]
    video = build_video_track(builder, video_items, canvas, options, resolve)
    video = add_layers(builder, video, layers, canvas, options, resolve)
    audio_from = len(builder.lines)
    audio = build_audio(builder, _items_of(timeline, {TrackKind.AUDIO}), total_ms, resolve)
    return MontagePlan(
        inputs=builder.inputs,
        graph=builder.lines,
        text_files=builder.text_files,
        video_label=video,
        audio_label=audio,
        duration_ms=total_ms,
        fps=canvas.fps,
        audio_from=audio_from,
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
