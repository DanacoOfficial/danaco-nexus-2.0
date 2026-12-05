# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/graph_audio.py
# Responsibility:   Implements graph_audio.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ścieżki dźwiękowe montażu: `adelay`, wyciszanie podkładu `sidechaincompress` i miks `amix`."""

import math
from collections.abc import Callable

from nexus_media.timeline import Item, LibraryItemSource, VoiceLineSource

from .escaping import format_seconds
from .graph_types import GraphBuilder, MediaFile, MontageError
from .presets import AUDIO_SAMPLE_RATE

# Przyjęty poziom lektora i próg kompresora wyznaczają współczynnik, przy którym podkład
# schodzi o zadaną liczbę decybeli pod lektora.
ASSUMED_VOICE_LEVEL_DB = -20.0
DUCK_THRESHOLD = 0.02
DUCK_ATTACK_MS = 20
DUCK_RELEASE_MS = 400
MAX_COMPRESSOR_RATIO = 20.0


def compressor_ratio(duck_db: float) -> float:
    excess_db = ASSUMED_VOICE_LEVEL_DB - 20 * math.log10(DUCK_THRESHOLD)
    ratio = 1 / (1 - min(abs(duck_db) / excess_db, 0.95))
    return round(min(ratio, MAX_COMPRESSOR_RATIO), 2)


def _item_chain(item: Item) -> str:
    audio = item.audio
    parts = [
        f"aresample={AUDIO_SAMPLE_RATE}",
        "aformat=sample_fmts=fltp:channel_layouts=stereo",
        f"atrim=duration={format_seconds(item.duration_ms)}",
        "asetpts=PTS-STARTPTS",
    ]
    if audio.gain_db:
        parts.append(f"volume={audio.gain_db}dB")
    if audio.fade_in_ms:
        parts.append(f"afade=t=in:st=0:d={format_seconds(audio.fade_in_ms)}")
    if audio.fade_out_ms:
        start = format_seconds(item.duration_ms - audio.fade_out_ms)
        parts.append(f"afade=t=out:st={start}:d={format_seconds(audio.fade_out_ms)}")
    if item.start_ms:
        parts.append(f"adelay=delays={item.start_ms}:all=1")
    return ",".join(parts)


def _input_options(item: Item) -> tuple[str, ...]:
    return ("-stream_loop", "-1") if isinstance(item.source, LibraryItemSource) else ()


def _mix(builder: GraphBuilder, labels: list[str], prefix: str) -> str:
    if len(labels) == 1:
        return labels[0]
    chain = f"amix=inputs={len(labels)}:duration=longest:normalize=0"
    return builder.add(labels, chain, builder.label(prefix))


def _duck(builder: GraphBuilder, signal: str, key: str, duck_db: float) -> str:
    chain = (
        f"sidechaincompress=threshold={DUCK_THRESHOLD}:ratio={compressor_ratio(duck_db)}"
        f":attack={DUCK_ATTACK_MS}:release={DUCK_RELEASE_MS}:makeup=1"
    )
    return builder.add([signal, key], chain, builder.label("ducked"))


def _is_voice(item: Item) -> bool:
    return isinstance(item.source, VoiceLineSource)


def build_audio(
    builder: GraphBuilder,
    items: list[Item],
    total_ms: int,
    resolve: Callable[[Item], MediaFile],
) -> str | None:
    """Miksuje ścieżki dźwiękowe do jednego strumienia; zwraca jego etykietę albo `None`."""
    if not items:
        return None
    voices = [item for item in items if _is_voice(item)]
    ducked = [item for item in items if not _is_voice(item) and item.audio.duck_under_voice_db < 0]
    if ducked and not voices:
        raise MontageError("Wyciszanie podkładu pod lektorem wymaga ścieżki z lektorem.")
    voice_labels = [_prepared(builder, item, resolve(item)) for item in voices]
    voice_bus = _mix(builder, voice_labels, "voice") if voice_labels else None
    copies = _split_voice(builder, voice_bus, len(ducked))
    mixed = [copies[0] if copies else voice_bus] if voice_bus else []
    keys = copies[1:]
    for item in (entry for entry in items if not _is_voice(entry)):
        label = _prepared(builder, item, resolve(item))
        if item in ducked:
            label = _duck(builder, label, keys.pop(0), item.audio.duck_under_voice_db)
        mixed.append(label)
    bus = _mix(builder, mixed, "mix")
    length = format_seconds(total_ms)
    return builder.add([bus], f"apad=whole_dur={length},atrim=duration={length}", "audio_raw")


def _prepared(builder: GraphBuilder, item: Item, media: MediaFile) -> str:
    if media.kind == "image":
        raise MontageError(f"Element dźwiękowy {item.id} wskazuje plik graficzny.")
    index = builder.add_input(media, _input_options(item))
    return builder.add([f"{index}:a"], _item_chain(item), builder.label("sound"))


def _split_voice(builder: GraphBuilder, voice_bus: str | None, ducked_count: int) -> list[str]:
    if voice_bus is None or ducked_count == 0:
        return []
    outputs = [builder.label("voicecopy") for _ in range(ducked_count + 1)]
    targets = "".join(f"[{name}]" for name in outputs)
    builder.lines.append(f"[{voice_bus}]asplit={len(outputs)}{targets}")
    return outputs

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
