# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/tests/test_in_process_engine.py
# Responsibility:   Implements test_in_process_engine.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from pathlib import Path

import httpx
import pytest
from audio_engine_fakes import CurrentApiVoice, FakeRecognizer, make_voice_files
from nexus_audio_api.engines.google_provider import GoogleSpeech
from nexus_audio_api.engines.in_process_engine import InProcessVoiceEngine
from nexus_audio_api.engines.piper_engine import PiperEngine
from nexus_audio_api.engines.voice_engine import VoiceUnavailable
from nexus_audio_api.engines.whisper_engine import WhisperEngine
from nexus_audio_api.settings import Settings

GOSIA = "pl_PL-gosia-medium"


def _engine(
    tmp_path: Path,
    voices: tuple[str, ...] = (GOSIA, "pl_PL-darkman-medium"),
    with_model: bool = True,
    google: GoogleSpeech | None = None,
    default_voice: str = "",
    recognizer: FakeRecognizer | None = None,
) -> InProcessVoiceEngine:
    tmp_path.mkdir(exist_ok=True)
    voice_dir = tmp_path / "piper"
    make_voice_files(voice_dir, *voices)
    model_dir = tmp_path / "whisper"
    model_dir.mkdir(exist_ok=True)
    if with_model:
        (model_dir / "model.bin").write_bytes(b"model")
    settings = Settings(tts_dir=voice_dir, stt_model_dir=model_dir, default_voice=default_voice)
    fake = recognizer or FakeRecognizer(["Dzień dobry"])
    return InProcessVoiceEngine(
        settings,
        piper=PiperEngine(voice_dir, loader=lambda model: CurrentApiVoice()),
        whisper=WhisperEngine(model_dir, 2, loader=lambda directory, threads: fake),
        google=google,
    )


def _google(tmp_path: Path, handler: httpx.MockTransport) -> GoogleSpeech:
    key_file = tmp_path / "klucz"
    key_file.write_text("klucz", encoding="utf-8")
    return GoogleSpeech(key_file, http=httpx.Client(transport=handler))


def test_google_is_disabled_by_default(tmp_path: Path) -> None:
    key_file = tmp_path / "klucz"
    key_file.write_text("klucz", encoding="utf-8")
    engine = InProcessVoiceEngine(Settings(google_key_file=key_file))
    assert engine._google is None
    enabled = InProcessVoiceEngine(Settings(google_enabled=True, google_key_file=key_file))
    assert enabled._google is not None


def test_default_voice_prefers_setting_then_first_available(tmp_path: Path) -> None:
    assert _engine(tmp_path).default_voice() == "pl_PL-darkman-medium"
    assert _engine(tmp_path, default_voice=GOSIA).default_voice() == GOSIA
    assert _engine(tmp_path, default_voice="brak").default_voice() == "pl_PL-darkman-medium"
    assert _engine(tmp_path / "pusty", voices=()).default_voice() == ""


def test_speak_cleans_markdown_and_returns_wav(tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    audio = engine.speak("**Dzień** dobry, [Nexus](https://x.pl)", GOSIA, 1.0)
    assert audio.content_type == "audio/wav"
    assert audio.data[:4] == b"RIFF"


def test_speak_rejects_empty_text_after_cleaning(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Brak tekstu"):
        _engine(tmp_path).speak("**  **")


def test_speak_without_voices_is_unavailable(tmp_path: Path) -> None:
    with pytest.raises(VoiceUnavailable):
        _engine(tmp_path, voices=()).speak("tekst")


def test_google_voice_without_provider_is_unavailable(tmp_path: Path) -> None:
    with pytest.raises(VoiceUnavailable, match="wyłączony"):
        _engine(tmp_path).speak("tekst", "google:pl-PL-Chirp3-HD-Aoede")


def test_google_failure_falls_back_to_local_voice(tmp_path: Path) -> None:
    google = _google(tmp_path, httpx.MockTransport(lambda request: httpx.Response(503)))
    audio = _engine(tmp_path, google=google).speak("tekst", "google:pl-PL-Chirp3-HD-Aoede")
    assert audio.content_type == "audio/wav"


def test_google_voice_returns_mp3(tmp_path: Path) -> None:
    google = _google(
        tmp_path, httpx.MockTransport(lambda r: httpx.Response(200, json={"audioContent": "TVAz"}))
    )
    audio = _engine(tmp_path, google=google).speak("tekst", "google:pl-PL-Chirp3-HD-Aoede")
    assert (audio.data, audio.content_type) == (b"MP3", "audio/mpeg")


def test_transcribe_uses_local_model(tmp_path: Path) -> None:
    result = _engine(tmp_path).transcribe(tmp_path / "a.wav")
    assert (result.text, result.language) == ("Dzień dobry", "pl")


def test_transcribe_without_model_is_unavailable(tmp_path: Path) -> None:
    engine = _engine(tmp_path, with_model=False)
    assert not engine.stt_available()
    with pytest.raises(VoiceUnavailable):
        engine.transcribe(tmp_path / "a.wav")


def test_google_empty_result_retries_with_local_model(tmp_path: Path) -> None:
    google = _google(
        tmp_path, httpx.MockTransport(lambda r: httpx.Response(200, json={"results": []}))
    )
    ffmpeg = tmp_path / "ffmpeg"
    ffmpeg.write_text("#!/bin/sh\nhead -c 64000 /dev/zero\n", encoding="utf-8")
    ffmpeg.chmod(0o700)
    google._ffmpeg = str(ffmpeg)
    result = _engine(tmp_path, google=google).transcribe(tmp_path / "a.wav")
    assert result.text == "Dzień dobry"


def test_warm_up_loads_every_model(tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    assert engine.loaded_models() == {GOSIA: False, "pl_PL-darkman-medium": False, "whisper": False}
    assert engine.warm_up() == {}
    assert all(engine.loaded_models().values())


def test_warm_up_reports_model_failure(tmp_path: Path) -> None:
    engine = _engine(tmp_path)

    def broken(directory: Path, threads: int) -> FakeRecognizer:
        raise RuntimeError("brak pamięci")

    engine._whisper._loader = broken
    assert engine.warm_up() == {"whisper": "brak pamięci"}
    assert engine.loaded_models()["whisper"] is False

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
