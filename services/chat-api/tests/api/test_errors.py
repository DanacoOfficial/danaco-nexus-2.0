# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/api/test_errors.py
# Responsibility:   Implements test_errors.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Błędy `application/problem+json` i identyfikator żądania w odpowiedziach."""

import httpx
import pytest
from fastapi import APIRouter, HTTPException
from nexus_api_contracts.problems import ProblemError

from nexus_chat.app import create_api_app
from nexus_chat.request_context import current_request_id
from support.runtime_factory import answering_runtime

router = APIRouter()


@router.get("/numbered")
async def numbered(number: int) -> dict[str, int]:
    return {"number": number}


@router.get("/problem")
async def problem() -> None:
    raise ProblemError("forbidden", "Brak zakresu.", reason="scope")


@router.get("/bad-request")
async def bad_request() -> None:
    raise HTTPException(status_code=400)


@router.get("/crash")
async def crash() -> None:
    raise RuntimeError("szczegół, który nie może wyciec")


@router.get("/identifier")
async def identifier() -> dict[str, str | None]:
    return {"request_id": current_request_id()}


@pytest.fixture
async def client() -> httpx.AsyncClient:
    app = create_api_app(answering_runtime(), routers=[router])
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    return httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1")


async def test_unknown_route_is_problem_not_found(client: httpx.AsyncClient) -> None:
    response = await client.get("/nie-ma-takiej-trasy")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["instance"] == "/nie-ma-takiej-trasy"


async def test_wrong_method_is_problem_not_found(client: httpx.AsyncClient) -> None:
    response = await client.post("/health/live")
    assert response.status_code == 404


async def test_other_http_error_is_problem_bad_request(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/chat/v1/bad-request")
    assert response.status_code == 400


async def test_validation_error_lists_pointer_of_field(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/chat/v1/numbered", params={"number": "abc"})
    assert response.status_code == 422
    errors = response.json()["errors"]
    assert errors[0]["pointer"] == "/query/number"


async def test_problem_error_keeps_status_and_reason(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/chat/v1/problem")
    assert response.status_code == 403
    assert response.json()["reason"] == "scope"


async def test_unexpected_error_hides_details(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/chat/v1/crash")
    assert response.status_code == 500
    assert "szczegół" not in response.text


async def test_ready_rejects_proxied_request(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/ready", headers={"X-Forwarded-For": "203.0.113.5"})
    assert response.status_code == 403
    assert response.json()["reason"] == "client_not_allowed"


async def test_request_id_is_generated_and_available_in_code(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/chat/v1/identifier")
    assert response.json()["request_id"] == response.headers["x-request-id"]


async def test_valid_request_id_from_client_is_kept(client: httpx.AsyncClient) -> None:
    sent = "3f0c1d52-8d0e-4c0e-9c52-0d6c9e3f7a11"
    response = await client.get("/api/chat/v1/identifier", headers={"X-Request-Id": sent})
    assert response.headers["x-request-id"] == sent

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
