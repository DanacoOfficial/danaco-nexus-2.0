# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-video-api/tests/test_video_api_health.py
# Responsibility:   Implements test_video_api_health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from fastapi.testclient import TestClient
from nexus_video_api import Settings, create_app


@pytest.mark.parametrize("path, status", [("/health/live", "live"), ("/health/ready", "ready")])
def test_health_endpoints(path: str, status: str) -> None:
    response = TestClient(create_app()).get(path)
    assert response.status_code == 200
    assert response.json() == {"status": status}


def test_unknown_route_is_404() -> None:
    assert TestClient(create_app()).get("/api/video/v1/unknown").status_code == 404


def test_settings_default_and_internal_port() -> None:
    settings = Settings()
    assert (settings.http_port, settings.internal_port) == (9430, 9431)


def test_settings_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_VIDEO_HTTP_PORT", "9435")
    assert Settings.from_environment().http_port == 9435


@pytest.mark.parametrize("value", ["abc", "0", "70000"])
def test_settings_reject_invalid_port(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_VIDEO_HTTP_PORT", value)
    with pytest.raises(ValueError):
        Settings.from_environment()


def test_settings_without_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DANACO_NEXUS_2_VIDEO_HTTP_PORT", raising=False)
    assert Settings.from_environment() == Settings()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
