# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/tests/test_whisper_engine.py
# Responsibility:   Implements test_whisper_engine.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from pathlib import Path

import pytest
from audio_engine_fakes import FakeRecognizer
from nexus_audio_api.engines.voice_engine import VoiceUnavailable
from nexus_audio_api.engines.whisper_engine import WhisperEngine


def _model_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "whisper-test"
    directory.mkdir()
    (directory / "model.bin").write_bytes(b"model")
    return directory


def test_transcribe_joins_segments_with_streaming_options(tmp_path: Path) -> None:
    recognizer = FakeRecognizer(["Faktura numer siedem.", "Termin trzydzieści dni."])
    engine = WhisperEngine(_model_dir(tmp_path), 4, loader=lambda directory, threads: recognizer)
    result = engine.transcribe(tmp_path / "nagranie.wav", "pl")
    assert result.text == "Faktura numer siedem. Termin trzydzieści dni."
    assert (result.language, result.duration) == ("pl", 1.23)
    options = recognizer.options[0]
    assert options["language"] == "pl"
    assert options["beam_size"] == 1
    assert options["vad_filter"] is True
    assert options["without_timestamps"] is True


def test_auto_language_is_detected_by_model(tmp_path: Path) -> None:
    recognizer = FakeRecognizer(["hello"], language="en")
    engine = WhisperEngine(_model_dir(tmp_path), 4, loader=lambda directory, threads: recognizer)
    assert engine.transcribe(tmp_path / "a.wav", "auto").language == "en"
    assert recognizer.options[0]["language"] is None


def test_model_loaded_once_with_configured_threads(tmp_path: Path) -> None:
    loads: list[int] = []

    def loader(directory: Path, threads: int) -> FakeRecognizer:
        loads.append(threads)
        return FakeRecognizer([])

    engine = WhisperEngine(_model_dir(tmp_path), 7, loader=loader)
    assert not engine.loaded()
    engine.transcribe(tmp_path / "a.wav")
    engine.transcribe(tmp_path / "b.wav")
    assert loads == [7]
    assert engine.loaded()
    assert engine.model_name == "whisper-test"


def test_missing_model_is_unavailable(tmp_path: Path) -> None:
    engine = WhisperEngine(tmp_path / "brak", 4)
    assert not engine.available()
    with pytest.raises(VoiceUnavailable):
        engine.warm_up()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
