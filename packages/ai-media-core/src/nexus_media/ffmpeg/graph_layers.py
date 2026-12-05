# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/graph_layers.py
# Responsibility:   Implements graph_layers.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Warstwy nałożone na wideo: klipy i obrazy (overlay) oraz napisy (`drawtext` z `textfile`)."""

import textwrap
from collections.abc import Callable

from nexus_media.timeline import Canvas, Item, TextSource

from .escaping import format_seconds, quote_option_value
from .graph_types import (
    GraphBuilder,
    MediaFile,
    MontageError,
    MontageOptions,
    TextStyle,
)

AVERAGE_GLYPH_WIDTH = 0.55
TEXT_WIDTH_SHARE = 0.86
MIN_FADE_SHARE = 4


def _window(item: Item) -> str:
    return f"between(t,{format_seconds(item.start_ms)},{format_seconds(item.end_ms)})"


def add_overlay(
    builder: GraphBuilder,
    base: str,
    item: Item,
    media: MediaFile,
    canvas: Canvas,
) -> str:
    """Nakłada klip lub obraz (na przykład PNG z przezroczystością) na wideo w oknie czasu elementu."""
    if media.kind == "audio":
        raise MontageError(f"Nakładka {item.id} wskazuje plik dźwiękowy.")
    index = builder.add_input(media)
    layer = builder.add(
        [f"{index}:v"],
        f"format=rgba,scale={canvas.width}:{canvas.height}:force_original_aspect_ratio=decrease,"
        f"setpts=PTS-STARTPTS+{format_seconds(item.start_ms)}/TB",
        builder.label("layer"),
    )
    chain = (
        f"overlay=x=(W-w)/2:y=(H-h)/2:eof_action=repeat:enable={quote_option_value(_window(item))}"
    )
    return builder.add([base, layer], chain, builder.label("over"))


def wrap_text(text: str, canvas: Canvas, style: TextStyle) -> str:
    """Łamie tekst na linie mieszczące się w szerokości kadru; drawtext sam nie zawija."""
    font_size = canvas.height * style.size_ratio
    max_chars = max(8, int(canvas.width * TEXT_WIDTH_SHARE / (font_size * AVERAGE_GLYPH_WIDTH)))
    paragraphs = [textwrap.fill(line, max_chars) for line in text.splitlines() if line.strip()]
    return "\n".join(paragraphs)


def _alpha(item: Item, style: TextStyle) -> str:
    fade = min(style.fade_s, item.duration_ms / 1000 / MIN_FADE_SHARE)
    start, end = item.start_ms / 1000, item.end_ms / 1000
    return (
        f"if(lt(t,{start + fade:.3f}),(t-{start:.3f})/{fade:.3f},"
        f"if(gt(t,{end - fade:.3f}),({end:.3f}-t)/{fade:.3f},1))"
    )


def add_text(
    builder: GraphBuilder,
    base: str,
    item: Item,
    canvas: Canvas,
    options: MontageOptions,
) -> str:
    """Dopisuje napis; treść trafia do pliku tekstowego, więc nie wymaga cytowania w grafie."""
    source = item.source
    if not isinstance(source, TextSource):
        raise MontageError(f"Element {item.id} na ścieżce tekstowej musi mieć źródło tekstowe.")
    style = options.text_styles.get(item.track, options.default_text_style)
    file_name = f"text-{item.id}.txt"
    builder.text_files[file_name] = wrap_text(source.text, canvas, style)
    anchor = style.portrait_y_ratio if canvas.height > canvas.width else style.y_ratio
    chain = (
        f"drawtext=fontfile={quote_option_value(options.font_file)}"
        f":textfile={quote_option_value(file_name)}:expansion=none"
        f":fontsize=h*{style.size_ratio}:fontcolor={style.color}"
        f":x=(w-text_w)/2:y=h*{anchor}-text_h/2:text_align=center"
        f":box=1:boxcolor={style.box_color}:boxborderw=h*0.012"
        f":alpha={quote_option_value(_alpha(item, style))}"
        f":enable={quote_option_value(_window(item))}"
    )
    return builder.add([base], chain, builder.label("text"))


def add_layers(
    builder: GraphBuilder,
    base: str,
    items: list[Item],
    canvas: Canvas,
    options: MontageOptions,
    resolve: Callable[[Item], MediaFile],
) -> str:
    """Nakłada elementy w podanej kolejności: warstwa wyższa dopisywana później."""
    current = base
    for item in items:
        if isinstance(item.source, TextSource):
            current = add_text(builder, current, item, canvas, options)
        else:
            current = add_overlay(builder, current, item, resolve(item), canvas)
    return current

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
