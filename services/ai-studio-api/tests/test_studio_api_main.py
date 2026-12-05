# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-studio-api/tests/test_studio_api_main.py
# Responsibility:   Implements test_studio_api_main.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
import uvicorn
from fastapi import FastAPI
from studio_api import main


def test_run_serves_app_on_configured_port(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[object, str, int]] = []

    def fake_serve(app: object, *, host: str, port: int) -> None:
        calls.append((app, host, port))

    monkeypatch.setenv("DANACO_NEXUS_2_STUDIO_HTTP_PORT", "9425")
    monkeypatch.setattr(uvicorn, "run", fake_serve)
    main.run()
    (app, host, port), = calls
    assert isinstance(app, FastAPI)
    assert (host, port) == ("127.0.0.1", 9425)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
