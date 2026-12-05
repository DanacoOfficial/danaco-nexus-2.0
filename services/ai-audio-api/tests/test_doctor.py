# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/tests/test_doctor.py
# Responsibility:   Implements test_doctor.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import time
from pathlib import Path

from audio_engine_fakes import CurrentApiVoice, FakeRecognizer, make_voice_files
from fastapi.testclient import TestClient
from nexus_audio_api import Settings, create_app
from nexus_audio_api.doctor import build_report, resident_memory_bytes, run_doctor
from nexus_audio_api.engines.in_process_engine import InProcessVoiceEngine
from nexus_audio_api.engines.piper_engine import PiperEngine
from nexus_audio_api.engines.whisper_engine import WhisperEngine


def _engine(tmp_path: Path, broken_voice: bool = False) -> InProcessVoiceEngine:
    voices = tmp_path / "piper"
    make_voice_files(voices, "pl_PL-gosia-medium")
    model_dir = tmp_path / "whisper"
    model_dir.mkdir()
    (model_dir / "model.bin").write_bytes(b"model")

    def load_voice(model: Path) -> object:
        if broken_voice:
            raise RuntimeError("uszkodzony model")
        return CurrentApiVoice()

    return InProcessVoiceEngine(
        Settings(tts_dir=voices, stt_model_dir=model_dir),
        piper=PiperEngine(voices, loader=load_voice),
        whisper=WhisperEngine(model_dir, 1, loader=lambda directory, threads: FakeRecognizer([])),
    )


def test_report_lists_loaded_models_after_warm_up(tmp_path: Path) -> None:
    report = run_doctor(_engine(tmp_path))
    assert report.ok
    assert report.as_dict()["models"] == {"pl_PL-gosia-medium": True, "whisper": True}
    assert report.as_dict()["status"] == "ok"


def test_report_without_warm_up_shows_unloaded_models(tmp_path: Path) -> None:
    report = run_doctor(_engine(tmp_path), warm_up=False)
    assert not report.ok
    assert report.models == {"pl_PL-gosia-medium": False, "whisper": False}


def test_report_is_error_when_model_failed(tmp_path: Path) -> None:
    report = run_doctor(_engine(tmp_path, broken_voice=True))
    assert not report.ok
    assert report.failures == {"pl_PL-gosia-medium": "uszkodzony model"}


def test_report_without_models_is_error(tmp_path: Path) -> None:
    engine = InProcessVoiceEngine(
        Settings(tts_dir=tmp_path / "brak", stt_model_dir=tmp_path / "brak")
    )
    report = build_report(engine)
    assert not report.ok
    assert (report.stt_available, report.tts_available) == (False, False)


def test_resident_memory_is_positive() -> None:
    assert resident_memory_bytes() > 1_000_000


def test_app_warms_up_engine_on_startup(tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    with TestClient(create_app(Settings(), engine)):
        deadline = time.monotonic() + 5
        while not all(engine.loaded_models().values()) and time.monotonic() < deadline:
            time.sleep(0.01)
        assert all(engine.loaded_models().values())


def test_app_skips_warm_up_when_disabled(tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    with TestClient(create_app(Settings(warm_up=False), engine)):
        pass
    assert not any(engine.loaded_models().values())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
