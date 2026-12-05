# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/tests/audio_engine_fakes.py
# Responsibility:   Implements audio_engine_fakes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Atrapy modeli i pliki modeli dla testów silników."""

import wave
from pathlib import Path

SAMPLE_RATE = 22050


def make_voice_files(directory: Path, *voice_ids: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for voice_id in voice_ids:
        (directory / f"{voice_id}.onnx").write_bytes(b"model")
        (directory / f"{voice_id}.onnx.json").write_text("{}", encoding="utf-8")


class CurrentApiVoice:
    """Klasa udaje głos z API piper-tts 1.3+ (`synthesize_wav` z `SynthesisConfig`)."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, float | None, float]] = []

    def synthesize_wav(self, text: str, wav_file: wave.Wave_write, *, syn_config: object) -> None:
        length_scale = getattr(syn_config, "length_scale", None)
        volume = getattr(syn_config, "volume", 0.0)
        self.calls.append((text, length_scale, volume))
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(b"\x00\x00" * 100)


class LegacyApiVoice:
    """Klasa udaje głos ze starszego API piper-tts (`synthesize` z `length_scale`)."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, float]] = []

    def synthesize(self, text: str, wav_file: wave.Wave_write, *, length_scale: float) -> None:
        self.calls.append((text, length_scale))
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(b"\x00\x00" * 50)


class FakeSegment:
    def __init__(self, text: str) -> None:
        self.text = text


class FakeInfo:
    def __init__(self, language: str, duration: float) -> None:
        self.language = language
        self.duration = duration


class FakeRecognizer:
    def __init__(self, texts: list[str], language: str = "pl", duration: float = 1.234) -> None:
        self.texts = texts
        self.info = FakeInfo(language, duration)
        self.options: list[dict[str, object]] = []

    def transcribe(self, audio: str, **options: object) -> tuple[list[FakeSegment], FakeInfo]:
        self.options.append({"audio": audio, **options})
        return [FakeSegment(f" {text} ") for text in self.texts], self.info

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
