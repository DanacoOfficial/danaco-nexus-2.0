"""API listy poleceń „/” dla menu w polu wiadomości (``GET /api/polecenia``)."""

from __future__ import annotations

from fastapi.testclient import TestClient
from test_api import client, login, set_password, settings  # noqa: F401 - fikstury pytest

from nexus.agent import polecenia
from nexus.config import Settings


def test_api_polecen_dla_menu(client: TestClient, settings: Settings) -> None:  # noqa: F811
    assert client.get("/api/polecenia").status_code == 401
    set_password(settings)
    login(client)
    dane = client.get("/api/polecenia").json()
    nazwy = {p["nazwa"] for p in dane["polecenia"]}
    assert {"compact", "simplify", "help"} <= nazwy and "config" not in nazwy
    assert [g["id"] for g in dane["grupy"]] == list(polecenia.GRUPY)
    czat = {p["nazwa"] for p in client.get("/api/polecenia", params={"tryb": "chat"}).json()["polecenia"]}
    assert "simplify" not in czat and "compact" in czat
