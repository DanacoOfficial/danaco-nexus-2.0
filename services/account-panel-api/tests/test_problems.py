# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/tests/test_problems.py
# Responsibility:   Implements test_problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import httpx
from fastapi import FastAPI
from home_api.config import Environment, Settings
from home_api.main import create_app
from home_api.request_id import REQUEST_ID_HEADER, RequestIdMiddleware
from starlette.types import Message, Receive, Scope, Send


async def _no_message() -> Message:
    return {"type": "lifespan.startup"}


async def _no_send(message: Message) -> None:
    return None


async def test_unknown_route_returns_problem_with_request_id(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/home/v1/nieistnieje")
    body = response.json()
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert body["type"] == "https://danaco-nexus.pl/problemy/not-found"
    assert body["instance"] == "/api/home/v1/nieistnieje"
    assert body["request_id"] == response.headers[REQUEST_ID_HEADER]


async def test_incoming_request_id_is_reused(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/live", headers={REQUEST_ID_HEADER: "abc12345-request"})
    assert response.headers[REQUEST_ID_HEADER] == "abc12345-request"


async def test_invalid_request_id_is_replaced(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/live", headers={REQUEST_ID_HEADER: "bad id"})
    assert response.headers[REQUEST_ID_HEADER] != "bad id"
    assert len(response.headers[REQUEST_ID_HEADER]) == 36


async def test_other_client_error_uses_generic_problem_type(client: httpx.AsyncClient) -> None:
    response = await client.post("/health/live")
    body = response.json()
    assert response.status_code == 405
    assert body["type"] == "https://danaco-nexus.pl/problemy/bad-request"


async def test_unexpected_error_hides_exception_text(settings: Settings) -> None:
    app: FastAPI = create_app(settings)

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("tajna treść wyjątku")

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:9200") as client:
        response = await client.get("/boom")
    assert response.status_code == 500
    assert "tajna" not in response.text
    assert response.json()["type"] == "https://danaco-nexus.pl/problemy/internal-error"
    assert response.headers[REQUEST_ID_HEADER] == response.json()["request_id"]


async def test_non_http_scope_passes_through_request_id_middleware() -> None:
    received: list[str] = []

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        received.append(scope["type"])

    await RequestIdMiddleware(inner)({"type": "lifespan"}, _no_message, _no_send)
    assert received == ["lifespan"]


async def test_validation_error_lists_fields(settings: Settings) -> None:
    app = create_app(Settings(environment=Environment.TEST))

    @app.get("/number")
    async def number(value: int) -> int:
        return value

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:9200") as client:
        response = await client.get("/number", params={"value": "x"})
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "query.value"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
