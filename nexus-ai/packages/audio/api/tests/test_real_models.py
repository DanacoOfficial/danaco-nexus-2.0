# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Zgodność z zainstalowanymi bibliotekami i modelami serwera; bez modeli testy są pomijane."""

import io
import wave
from collections.abc import Iterator
from pathlib import Path

import pytest
from nexus_audio_api.engines.in_process_engine import InProcessVoiceEngine
from nexus_audio_api.settings import DEFAULT_STT_MODEL_DIR, DEFAULT_TTS_DIR, Settings

VOICE_ID = "pl_PL-gosia-medium"
SENTENCE = "Dzień dobry, zapraszamy do Nexusa."

pytestmark = pytest.mark.skipif(
    not (DEFAULT_TTS_DIR / f"{VOICE_ID}.onnx").is_file()
    or not (DEFAULT_STT_MODEL_DIR / "model.bin").is_file(),
    reason="brak modeli mowy w katalogach serwera",
)


@pytest.fixture(scope="module")
def engine() -> Iterator[InProcessVoiceEngine]:
    yield InProcessVoiceEngine(Settings())


def test_installed_piper_synthesizes_polish_speech(engine: InProcessVoiceEngine) -> None:
    audio = engine.speak(SENTENCE, VOICE_ID)
    assert audio.content_type == "audio/wav"
    with wave.open(io.BytesIO(audio.data)) as wav:
        assert wav.getframerate() == 22050
        assert wav.getnframes() / wav.getframerate() > 1.5


def test_installed_whisper_recognizes_synthesized_speech(
    engine: InProcessVoiceEngine, tmp_path: Path
) -> None:
    recording = tmp_path / "wypowiedz.wav"
    recording.write_bytes(engine.speak(SENTENCE, VOICE_ID).data)
    result = engine.transcribe(recording, "pl")
    text = result.text.lower()
    assert result.language == "pl"
    assert all(stem in text for stem in ("dzień", "dobr", "zaprasz"))
    assert engine.loaded_models()["whisper-large-v3-turbo"]
