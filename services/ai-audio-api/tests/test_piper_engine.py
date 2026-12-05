# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/tests/test_piper_engine.py
# Responsibility:   Implements test_piper_engine.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import io
import wave
from pathlib import Path

import pytest
from audio_engine_fakes import (
    SAMPLE_RATE,
    CurrentApiVoice,
    LegacyApiVoice,
    make_voice_files,
)
from nexus_audio_api.engines.piper_engine import PiperEngine, synthesize
from nexus_audio_api.engines.voice_engine import VoiceUnavailable


def _wav_bytes(voice: object, speed: float = 1.0) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        synthesize(voice, "Dzień dobry", wav, speed)
    return buffer.getvalue()


def test_current_api_receives_length_scale_and_reduced_volume() -> None:
    voice = CurrentApiVoice()
    data = _wav_bytes(voice, speed=2.0)
    assert voice.calls == [("Dzień dobry", 0.5, 0.8)]
    with wave.open(io.BytesIO(data)) as wav:
        assert wav.getframerate() == SAMPLE_RATE


def test_legacy_api_receives_length_scale() -> None:
    voice = LegacyApiVoice()
    _wav_bytes(voice, speed=0.5)
    assert voice.calls == [("Dzień dobry", 2.0)]


@pytest.mark.parametrize("speed, expected", [(10.0, 0.5), (0.01, 2.0), (1.0, 1.0)])
def test_speed_is_clamped(speed: float, expected: float) -> None:
    voice = LegacyApiVoice()
    _wav_bytes(voice, speed=speed)
    assert voice.calls[0][1] == expected


def test_voices_list_only_complete_models(tmp_path: Path) -> None:
    make_voice_files(tmp_path, "pl_PL-gosia-medium", "pl_PL-darkman-medium")
    (tmp_path / "bez-konfiguracji.onnx").write_bytes(b"x")
    voices = PiperEngine(tmp_path).voices()
    assert [(voice.id, voice.name, voice.engine) for voice in voices] == [
        ("pl_PL-darkman-medium", "Marek (lokalny)", "piper"),
        ("pl_PL-gosia-medium", "Gosia (lokalny)", "piper"),
    ]


def test_missing_directory_has_no_voices(tmp_path: Path) -> None:
    assert PiperEngine(tmp_path / "brak").voices() == []


def test_voice_is_loaded_once_and_kept(tmp_path: Path) -> None:
    make_voice_files(tmp_path, "pl_PL-gosia-medium")
    loaded: list[Path] = []

    def loader(model: Path) -> object:
        loaded.append(model)
        return CurrentApiVoice()

    engine = PiperEngine(tmp_path, loader=loader)
    engine.speak("raz", "pl_PL-gosia-medium")
    engine.speak("dwa", "pl_PL-gosia-medium")
    assert len(loaded) == 1
    assert engine.loaded_voices() == {"pl_PL-gosia-medium"}


def test_unknown_voice_is_unavailable(tmp_path: Path) -> None:
    with pytest.raises(VoiceUnavailable):
        PiperEngine(tmp_path, loader=lambda model: CurrentApiVoice()).speak("x", "brak")


def test_warm_up_loads_all_voices_and_reports_failures(tmp_path: Path) -> None:
    make_voice_files(tmp_path, "dobry", "zepsuty")

    def loader(model: Path) -> object:
        if model.stem == "zepsuty":
            raise RuntimeError("uszkodzony model")
        return CurrentApiVoice()

    engine = PiperEngine(tmp_path, loader=loader)
    assert engine.warm_up() == {"zepsuty": "uszkodzony model"}
    assert engine.loaded_voices() == {"dobry"}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
