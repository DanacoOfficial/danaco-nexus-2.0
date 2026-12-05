# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/tests/test_config_and_server.py
# Responsibility:   Implements test_config_and_server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
import uvicorn
from home_api import server
from home_api.config import Environment, get_settings


def test_settings_read_prefixed_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_HOME_ENVIRONMENT", "staging")
    monkeypatch.setenv("DANACO_NEXUS_2_HOME_HTTP_PORT", "9205")
    get_settings.cache_clear()
    settings = get_settings()
    get_settings.cache_clear()
    assert settings.environment is Environment.STAGING
    assert settings.http_port == 9205
    assert settings.internal_port == 9201
    assert settings.host == "127.0.0.1"


def test_settings_default_database_is_unset() -> None:
    assert get_settings().database_url is None
    get_settings.cache_clear()


async def test_serve_starts_public_and_internal_servers(monkeypatch: pytest.MonkeyPatch) -> None:
    started: list[int] = []

    class FakeServer:
        def __init__(self, config: uvicorn.Config) -> None:
            self.port = config.port

        async def serve(self) -> None:
            started.append(self.port)

    monkeypatch.setattr(uvicorn, "Server", FakeServer)
    await server.serve()
    assert started == [9200, 9201]


def test_run_executes_serve(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    async def fake_serve() -> None:
        calls.append("serve")

    monkeypatch.setattr(server, "serve", fake_serve)
    server.run()
    assert calls == ["serve"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
