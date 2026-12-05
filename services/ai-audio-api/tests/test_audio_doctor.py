# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/tests/test_audio_doctor.py
# Responsibility:   Implements test_audio_doctor.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
from pathlib import Path

import pytest
from audio_api import doctor


def test_doctor_reports_error_when_models_are_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_STT_MODEL_DIR", str(tmp_path / "brak-stt"))
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_TTS_DIR", str(tmp_path / "brak-tts"))
    assert doctor.run([]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "error"
    assert report["models"] == {}
    assert report["resident_memory_bytes"] > 0


def test_doctor_main_exits_with_report_code(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_STT_MODEL_DIR", str(tmp_path / "brak-stt"))
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_TTS_DIR", str(tmp_path / "brak-tts"))
    monkeypatch.setattr("sys.argv", ["audio-doctor", "--no-warm-up"])
    with pytest.raises(SystemExit) as exit_info:
        doctor.main()
    assert exit_info.value.code == 1

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
