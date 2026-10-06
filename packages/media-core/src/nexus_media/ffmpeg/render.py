"""Render montażu w dwóch przebiegach `loudnorm`, niezależnie od sposobu uruchamiania ffmpeg."""

from collections.abc import Callable

from .commands import FfmpegCommand, encode_command, measure_command
from .graph_types import MontagePlan
from .loudness import LoudnessTarget, parse_measurement
from .presets import EncodingPreset

CommandRunner = Callable[[FfmpegCommand], str]
"""Uruchamia polecenie i zwraca tekst ze stderr (w nim jest wynik pomiaru głośności)."""


def render_montage(
    plan: MontagePlan,
    preset: EncodingPreset,
    output: str,
    run: CommandRunner,
    target: LoudnessTarget | None = None,
) -> None:
    """Mierzy głośność (gdy jest dźwięk), potem koduje wynik do pliku `output`."""
    target = target or LoudnessTarget()
    measurement = None
    if plan.audio_label is not None:
        measurement = parse_measurement(run(measure_command(plan, target)))
    run(encode_command(plan, preset, output, target, measurement))
