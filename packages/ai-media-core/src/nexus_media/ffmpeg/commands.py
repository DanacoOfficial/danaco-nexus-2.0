# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/commands.py
# Responsibility:   Implements commands.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenia `ffmpeg` dla planu montażu: pomiar głośności i kodowanie końcowe."""

from dataclasses import dataclass, field

from .escaping import format_seconds
from .graph_types import MontagePlan
from .loudness import (
    LoudnessMeasurement,
    LoudnessTarget,
    measure_filter,
    normalize_filter,
)
from .presets import EncodingPreset

FILTER_SCRIPT_NAME = "filtergraph.txt"
BASE_ARGUMENTS = ("-nostdin", "-hide_banner", "-nostats", "-y")


@dataclass(frozen=True)
class FfmpegCommand:
    """Argumenty `ffmpeg` i pliki, które muszą leżeć w katalogu roboczym przed uruchomieniem."""

    arguments: list[str]
    files: dict[str, str] = field(default_factory=dict)


def _common(plan: MontagePlan, script: str) -> FfmpegCommand:
    arguments = list(BASE_ARGUMENTS)
    for spec in plan.inputs:
        arguments += spec.arguments()
    arguments += ["-/filter_complex", FILTER_SCRIPT_NAME]
    return FfmpegCommand(arguments, {**plan.text_files, FILTER_SCRIPT_NAME: script})


def measure_command(plan: MontagePlan, target: LoudnessTarget) -> FfmpegCommand:
    """Pierwszy przebieg: tylko dźwięk, wynik pomiaru `loudnorm` pojawia się w stderr."""
    if plan.audio_label is None:
        raise ValueError("Montaż bez dźwięku nie wymaga pomiaru głośności.")
    command = _common(plan, plan.script(measure_filter(target), with_video=False))
    command.arguments.extend(["-map", "[audio_out]", "-vn", "-f", "null", "-"])
    return command


def encode_command(
    plan: MontagePlan,
    preset: EncodingPreset,
    output: str,
    target: LoudnessTarget,
    measurement: LoudnessMeasurement | None,
) -> FfmpegCommand:
    """Funkcja buduje drugi przebieg: kodowanie z korektą głośności według pomiaru z pierwszego
    przebiegu."""
    if (plan.audio_label is None) != (measurement is None):
        raise ValueError("Pomiar głośności jest wymagany tylko wtedy, gdy montaż ma dźwięk.")
    tail = normalize_filter(target, measurement) if measurement else None
    command = _common(plan, plan.script(tail))
    command.arguments.extend(["-map", f"[{plan.video_label}]"])
    if plan.audio_output_label:
        command.arguments.extend(["-map", f"[{plan.audio_output_label}]"])
    command.arguments.extend(["-r", str(plan.fps), "-t", format_seconds(plan.duration_ms)])
    command.arguments.extend(preset.arguments(plan.fps, plan.audio_label is not None))
    command.arguments.append(output)
    return command

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
