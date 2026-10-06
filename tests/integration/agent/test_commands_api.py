"""API listy poleceń „/” dla menu w polu wiadomości (``GET /api/polecenia``)."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from nexus_agent.account_services import default_account_services
from nexus_agent.config import Settings
from nexus_agent.db import Database
from nexus_agent.engine import commands
from support.api_app import OWNER_HEADER, build_app


def test_api_polecen_dla_menu(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data")
    database = Database(f"sqlite+aiosqlite:///{(tmp_path / 'api.db').as_posix()}")
    client = TestClient(build_app(settings, database, default_account_services(settings)))
    headers = {OWNER_HEADER: str(uuid.uuid4())}

    assert client.get("/api/polecenia").status_code == 401
    dane = client.get("/api/polecenia", headers=headers).json()
    nazwy = {p["nazwa"] for p in dane["polecenia"]}
    assert {"compact", "simplify", "help"} <= nazwy and "config" not in nazwy
    assert [g["id"] for g in dane["grupy"]] == list(commands.GRUPY)
    czat = client.get("/api/polecenia", params={"tryb": "chat"}, headers=headers).json()["polecenia"]
    assert "simplify" not in {p["nazwa"] for p in czat} and "compact" in {p["nazwa"] for p in czat}
