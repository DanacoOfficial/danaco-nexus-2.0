# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/graph_video.py
# Responsibility:   Implements graph_video.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ścieżka wideo montażu: ujęcia (zoompan, tpad/trim), twarde cięcia i przejścia `xfade`."""

from collections.abc import Callable
from itertools import pairwise

from nexus_media.timeline import CameraMove, Canvas, ClipSource, Item

from .escaping import format_seconds, quote_option_value
from .graph_types import GraphBuilder, MediaFile, MontageError, MontageOptions

ZoomExpressions = tuple[str, str, str]


def _camera_expressions(move: CameraMove, frames: int, zoom: float) -> ZoomExpressions:
    gain = round(zoom - 1, 4)
    center_x, center_y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    progress = f"on/{max(frames, 1)}"
    table: dict[CameraMove, ZoomExpressions] = {
        CameraMove.NONE: ("1", "0", "0"),
        CameraMove.ZOOM_IN: (f"1+{gain}*{progress}", center_x, center_y),
        CameraMove.ZOOM_OUT: (f"{zoom}-{gain}*{progress}", center_x, center_y),
        CameraMove.PAN_LEFT: (str(zoom), f"(iw-iw/zoom)*(1-{progress})", center_y),
        CameraMove.PAN_RIGHT: (str(zoom), f"(iw-iw/zoom)*{progress}", center_y),
    }
    return table[move]


def frames_for(duration_ms: int, fps: int) -> int:
    return max(1, round(duration_ms * fps / 1000))


def _still_chain(item: Item, canvas: Canvas, options: MontageOptions) -> str:
    frames = frames_for(item.duration_ms, canvas.fps)
    wide_w, wide_h = canvas.width * options.oversample, canvas.height * options.oversample
    zoom, x, y = _camera_expressions(item.effects.camera, frames, options.camera_zoom)
    return (
        f"scale={wide_w}:{wide_h}:force_original_aspect_ratio=increase,crop={wide_w}:{wide_h},"
        f"setsar=1,zoompan=z={quote_option_value(zoom)}:x={quote_option_value(x)}"
        f":y={quote_option_value(y)}:d={frames}:s={canvas.width}x{canvas.height}:fps={canvas.fps},"
        "format=yuv420p"
    )


def _clip_chain(item: Item, media: MediaFile, canvas: Canvas) -> str:
    missing_ms = item.duration_ms
    if media.duration_s is not None:
        missing_ms = max(0, item.duration_ms - round(media.duration_s * 1000))
    pad = f",tpad=stop_mode=clone:stop_duration={format_seconds(missing_ms)}" if missing_ms else ""
    return (
        f"scale={canvas.width}:{canvas.height}:force_original_aspect_ratio=increase,"
        f"crop={canvas.width}:{canvas.height},setsar=1,fps={canvas.fps}{pad},"
        f"trim=duration={format_seconds(item.duration_ms)},setpts=PTS-STARTPTS,format=yuv420p"
    )


def _shot(
    builder: GraphBuilder,
    item: Item,
    media: MediaFile,
    canvas: Canvas,
    options: MontageOptions,
) -> str:
    if media.kind == "audio":
        raise MontageError(f"Ujęcie {item.id} wskazuje plik dźwiękowy.")
    index = builder.add_input(media)
    chain = (
        _still_chain(item, canvas, options)
        if media.kind == "image"
        else _clip_chain(item, media, canvas)
    )
    return builder.add([f"{index}:v"], chain, builder.label("shot"))


def _check_sequence(items: list[Item]) -> None:
    previous_transition = 0
    for before, current in pairwise(items):
        transition = current.effects.transition_in
        overlap = before.end_ms - current.start_ms
        expected = transition.duration_ms if transition else 0
        if overlap > 0 and overlap != expected:
            raise MontageError(f"Ujęcia {before.id} i {current.id} nakładają się bez przejścia.")
        if transition and overlap != expected:
            raise MontageError(f"Przejście przed {current.id} nie pasuje do nakładania ujęć.")
        if expected + previous_transition > before.duration_ms or expected > current.duration_ms:
            raise MontageError(f"Przejście przed {current.id} jest dłuższe niż sąsiednie ujęcia.")
        previous_transition = expected


def _background(builder: GraphBuilder, canvas: Canvas, gap_ms: int) -> str:
    source = (
        f"color=c={canvas.background.replace('#', '0x')}:s={canvas.width}x{canvas.height}"
        f":r={canvas.fps}:d={format_seconds(gap_ms)},format=yuv420p,setsar=1"
    )
    label = builder.label("gap")
    builder.lines.append(f"{source}[{label}]")
    return label


def build_video_track(
    builder: GraphBuilder,
    items: list[Item],
    canvas: Canvas,
    options: MontageOptions,
    resolve: Callable[[Item], MediaFile],
) -> str:
    """Układa ujęcia po kolei i zwraca etykietę gotowego strumienia wideo."""
    ordered = sorted(items, key=lambda item: item.start_ms)
    _check_sequence(ordered)
    accumulated = _shot(builder, ordered[0], resolve(ordered[0]), canvas, options)
    for before, current in pairwise(ordered):
        shot = _shot(builder, current, resolve(current), canvas, options)
        transition = current.effects.transition_in
        if transition:
            xfade = options.transitions.xfade_filter(
                transition.id, transition.duration_ms, current.start_ms
            )
            accumulated = builder.add([accumulated, shot], xfade, builder.label("seq"))
            continue
        parts = [accumulated, shot]
        gap_ms = current.start_ms - before.end_ms
        if gap_ms > 0:
            parts.insert(1, _background(builder, canvas, gap_ms))
        accumulated = builder.add(parts, f"concat=n={len(parts)}:v=1:a=0", builder.label("seq"))
    return accumulated


def clip_media_key(item: Item) -> str:
    source = item.source
    if not isinstance(source, ClipSource):
        raise MontageError(f"Element {item.id} na ścieżce wideo musi mieć źródło typu klip.")
    return source.clip_id

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
