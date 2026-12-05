# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/ffmpeg/loudness.py
# Responsibility:   Implements loudness.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Normalizacja głośności `loudnorm` w dwóch przebiegach (pomiar, potem korekta liniowa)."""

import json
import math
import re
from dataclasses import dataclass

from .presets import AUDIO_SAMPLE_RATE


class LoudnessError(ValueError):
    """Wynik pomiaru głośności jest nieczytelny albo materiał jest cichy."""


@dataclass(frozen=True)
class LoudnessTarget:
    integrated: float = -16.0
    true_peak: float = -1.5
    loudness_range: float = 11.0

    def _base(self) -> str:
        return f"loudnorm=I={self.integrated}:TP={self.true_peak}:LRA={self.loudness_range}"


@dataclass(frozen=True)
class LoudnessMeasurement:
    input_i: float
    input_tp: float
    input_lra: float
    input_thresh: float
    target_offset: float


_MEASUREMENT_KEYS = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
_JSON_BLOCK = re.compile(r"\{[^{}]*\}", re.DOTALL)


def measure_filter(target: LoudnessTarget) -> str:
    return f"{target._base()}:print_format=json"


def parse_measurement(ffmpeg_stderr: str) -> LoudnessMeasurement:
    """Czyta ostatni blok JSON wypisany przez `loudnorm` na końcu pierwszego przebiegu."""
    blocks = _JSON_BLOCK.findall(ffmpeg_stderr)
    if not blocks:
        raise LoudnessError("Brak wyniku pomiaru głośności w danych wyjściowych ffmpeg.")
    try:
        raw = json.loads(blocks[-1])
        values = [float(raw[key]) for key in _MEASUREMENT_KEYS]
    except (ValueError, KeyError, TypeError) as error:
        raise LoudnessError("Wynik pomiaru głośności ma niepoprawny format.") from error
    if not all(math.isfinite(value) for value in values):
        raise LoudnessError("Ścieżka dźwiękowa jest zbyt cicha, by ją znormalizować.")
    return LoudnessMeasurement(*values)


def normalize_filter(target: LoudnessTarget, measurement: LoudnessMeasurement) -> str:
    """Funkcja zwraca filtr drugiego przebiegu: korektę liniową z zapisanym pomiarem i powrót do 48
    kHz."""
    return (
        f"{target._base()}:measured_I={measurement.input_i}:measured_TP={measurement.input_tp}"
        f":measured_LRA={measurement.input_lra}:measured_thresh={measurement.input_thresh}"
        f":offset={measurement.target_offset}:linear=true,aresample={AUDIO_SAMPLE_RATE}"
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
