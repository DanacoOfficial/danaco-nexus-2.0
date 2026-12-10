# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_commands_api.py
# Responsibility:   Implements test_commands_api.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""API listy poleceń „/” dla menu w polu wiadomości (``GET /api/agent/v1/commands``)."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from nexus_agent.account_services import default_account_services
from nexus_agent.config import Settings
from nexus_agent.db import Database
from nexus_agent.engine.command_catalog import GROUP

from support.api_app import OWNER_HEADER, build_app


def test_commands_api_for_menu(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data")
    database = Database(f"sqlite+aiosqlite:///{(tmp_path / 'api.db').as_posix()}")
    client = TestClient(build_app(settings, database, default_account_services(settings)))
    headers = {OWNER_HEADER: str(uuid.uuid4())}

    assert client.get("/api/agent/v1/commands").status_code == 401
    data = client.get("/api/agent/v1/commands", headers=headers).json()
    names = {p["nazwa"] for p in data["polecenia"]}
    assert {"compact", "simplify", "help"} <= names and "config" not in names
    assert [g["id"] for g in data["grupy"]] == list(GROUP)
    chat = client.get("/api/agent/v1/commands", params={"mode": "chat"}, headers=headers).json()[
        "polecenia"
    ]
    assert "simplify" not in {p["nazwa"] for p in chat} and "compact" in {p["nazwa"] for p in chat}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
