# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/tests/test_health.py
# Responsibility:   Implements test_health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import httpx
import pytest
from home_api.config import Environment, Settings
from home_api.health import check_database
from home_api.main import create_app
from sqlalchemy.ext.asyncio import create_async_engine


async def test_live_returns_ok(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("header", ["X-Forwarded-For", "Forwarded", "Via"])
async def test_live_rejects_proxied_request(client: httpx.AsyncClient, header: str) -> None:
    response = await client.get("/health/live", headers={header: "203.0.113.7"})
    assert response.status_code == 403
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["type"] == "https://danaco-nexus.pl/problemy/forbidden"


async def test_ready_light_reports_component(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/ready", params={"rodzaj": "lekka"})
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "ok"
    assert body["skladnik"] == "home"
    assert body["srodowisko"] == "test"
    assert body["wersja"] == "1.2.3"
    assert [check["nazwa"] for check in body["kontrole"]] == ["configuration"]


async def test_ready_defaults_to_light_check(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/ready")
    assert response.status_code == 200
    assert len(response.json()["kontrole"]) == 1


async def test_ready_rejects_unknown_kind(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/ready", params={"rodzaj": "nieznana"})
    assert response.status_code == 422
    assert response.json()["type"] == "https://danaco-nexus.pl/problemy/validation-failed"


async def test_ready_rejects_proxied_request(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/ready", headers={"Via": "1.1 proxy"})
    assert response.status_code == 403


async def test_heavy_check_warns_without_database(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/ready", params={"rodzaj": "ciezka"})
    database = response.json()["kontrole"][1]
    assert response.status_code == 200
    assert database["nazwa"] == "database"
    assert database["ostrzezenie"] is True


async def test_heavy_check_passes_with_reachable_database() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    app = create_app(Settings(environment=Environment.TEST), engine=engine)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:9200") as client:
        response = await client.get("/health/ready", params={"rodzaj": "ciezka"})
    await engine.dispose()
    assert response.status_code == 200
    assert response.json()["kontrole"][1]["ok"] is True


async def test_heavy_check_fails_with_unreachable_database() -> None:
    engine = create_async_engine("sqlite+aiosqlite:////nonexistent-directory/home.db")
    app = create_app(Settings(environment=Environment.TEST), engine=engine)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:9200") as client:
        response = await client.get("/health/ready", params={"rodzaj": "ciezka"})
    await engine.dispose()
    body = response.json()
    assert response.status_code == 503
    assert body["status"] == "error"
    assert "nonexistent" not in response.text


async def test_check_database_hides_exception_details() -> None:
    engine = create_async_engine("sqlite+aiosqlite:////nonexistent-directory/home.db")
    result = await check_database(engine)
    await engine.dispose()
    assert result.ok is False
    assert result.szczegoly == "Baza danych nie odpowiada."

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
