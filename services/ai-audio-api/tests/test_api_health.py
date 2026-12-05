# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/tests/test_api_health.py
# Responsibility:   Implements test_api_health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from fastapi.testclient import TestClient
from nexus_audio_api import Settings, create_app


@pytest.mark.parametrize("path, status", [("/health/live", "live"), ("/health/ready", "ready")])
def test_health_endpoints(path: str, status: str) -> None:
    response = TestClient(create_app()).get(path)
    assert response.status_code == 200
    assert response.json() == {"status": status}


def test_unknown_route_is_404() -> None:
    assert TestClient(create_app()).get("/api/audio/v1/unknown").status_code == 404


def test_settings_default_and_internal_port() -> None:
    settings = Settings()
    assert (settings.http_port, settings.internal_port) == (9440, 9441)


def test_settings_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_HTTP_PORT", "9445")
    assert Settings.from_environment().http_port == 9445


@pytest.mark.parametrize("value", ["abc", "0", "70000"])
def test_settings_reject_invalid_port(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_HTTP_PORT", value)
    with pytest.raises(ValueError):
        Settings.from_environment()


def test_settings_without_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DANACO_NEXUS_2_AUDIO_HTTP_PORT", raising=False)
    assert Settings.from_environment() == Settings()


def test_engine_settings_defaults() -> None:
    settings = Settings()
    assert settings.google_enabled is False
    assert settings.warm_up is True
    assert settings.default_voice == ""


def test_engine_settings_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_STT_MODEL_DIR", "/modele/stt")
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_TTS_DIR", "/modele/tts")
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_DEFAULT_VOICE", "pl_PL-gosia-medium")
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_THREADS", "4")
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_WARM_UP", "off")
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_GOOGLE_ENABLED", "TRUE")
    monkeypatch.setenv("DANACO_NEXUS_2_AUDIO_GOOGLE_KEY_FILE", "/klucze/google")
    settings = Settings.from_environment()
    assert (str(settings.stt_model_dir), str(settings.tts_dir)) == ("/modele/stt", "/modele/tts")
    assert (settings.default_voice, settings.threads) == ("pl_PL-gosia-medium", 4)
    assert (settings.warm_up, settings.google_enabled) == (False, True)
    assert str(settings.google_key_file) == "/klucze/google"


@pytest.mark.parametrize(
    "name, value",
    [("DANACO_NEXUS_2_AUDIO_THREADS", "0"), ("DANACO_NEXUS_2_AUDIO_WARM_UP", "może"), ("DANACO_NEXUS_2_AUDIO_THREADS", "x")],
)
def test_engine_settings_reject_invalid_values(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match=name):
        Settings.from_environment()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
