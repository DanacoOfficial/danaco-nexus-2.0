# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres/test_idempotency.py
# Responsibility:   Implements test_idempotency.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Idempotency-Key (overview.md, załącznik „Konwencje API”, rozdział „Idempotencja (`Idempotency-Key`)”) na tabeli `idempotency_requests`."""

import asyncio
import uuid
from typing import Any

import httpx
import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from nexus_api_contracts.problems import ProblemError
from nexus_billing.idempotency import execute_idempotent, purge_expired
from nexus_billing.problems import install_error_handlers, install_request_id
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

pytestmark = pytest.mark.postgres


@pytest.fixture
def calls() -> list[bytes]:
    return []


@pytest.fixture
def gate() -> asyncio.Event:
    return asyncio.Event()


@pytest.fixture
def app(engine: AsyncEngine, calls: list[bytes], gate: asyncio.Event) -> FastAPI:
    application = FastAPI()
    install_request_id(application)
    install_error_handlers(application)

    @application.post("/api/billing/v1/things")
    async def create_thing(request: Request) -> JSONResponse:
        async def handler() -> tuple[int, Any]:
            calls.append(await request.body())
            await gate.wait()
            return 201, {"id": len(calls)}

        return await execute_idempotent(engine, request, caller="account-1", handler=handler)

    @application.post("/api/billing/v1/failing")
    async def failing(request: Request) -> JSONResponse:
        async def handler() -> tuple[int, Any]:
            raise ProblemError("not-found", "Nie ma takiego zasobu.")

        return await execute_idempotent(engine, request, caller="account-1", handler=handler)

    return application


@pytest.fixture
def http(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://billing")


def key_header() -> dict[str, str]:
    return {"Idempotency-Key": str(uuid.uuid4())}


async def test_repeat_with_same_body_returns_stored_response(
    http: httpx.AsyncClient, calls: list[bytes], gate: asyncio.Event
) -> None:
    gate.set()
    headers = key_header()
    first = await http.post("/api/billing/v1/things", json={"a": 1}, headers=headers)
    second = await http.post("/api/billing/v1/things", json={"a": 1}, headers=headers)
    assert (first.status_code, first.json()) == (201, {"id": 1})
    assert (second.status_code, second.json()) == (201, {"id": 1})
    assert second.headers["Idempotent-Replayed"] == "true"
    assert "Idempotent-Replayed" not in first.headers
    assert len(calls) == 1


async def test_other_body_with_same_key_returns_422(
    http: httpx.AsyncClient, gate: asyncio.Event
) -> None:
    gate.set()
    headers = key_header()
    await http.post("/api/billing/v1/things", json={"a": 1}, headers=headers)
    response = await http.post("/api/billing/v1/things", json={"a": 2}, headers=headers)
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["type"].endswith("idempotency-key-reused")


async def test_request_in_progress_returns_409(
    http: httpx.AsyncClient, gate: asyncio.Event
) -> None:
    headers = key_header()
    running = asyncio.create_task(http.post("/api/billing/v1/things", json={}, headers=headers))
    await asyncio.sleep(0.3)
    conflict = await http.post("/api/billing/v1/things", json={}, headers=headers)
    gate.set()
    first = await running
    assert conflict.status_code == 409
    assert conflict.json()["conflict"] == "idempotency_in_progress"
    assert conflict.headers["Retry-After"] == "1"
    assert first.status_code == 201


async def test_missing_and_malformed_key_return_422(
    http: httpx.AsyncClient, gate: asyncio.Event
) -> None:
    gate.set()
    missing = await http.post("/api/billing/v1/things", json={})
    malformed = await http.post(
        "/api/billing/v1/things", json={}, headers={"Idempotency-Key": "nie-uuid"}
    )
    assert [missing.status_code, malformed.status_code] == [422, 422]
    assert missing.json()["errors"][0]["code"] == "idempotency_key_required"
    assert malformed.json()["errors"][0]["code"] == "idempotency_key_invalid"


async def test_failed_request_releases_key_for_retry(http: httpx.AsyncClient) -> None:
    headers = key_header()
    first = await http.post("/api/billing/v1/failing", json={}, headers=headers)
    second = await http.post("/api/billing/v1/failing", json={}, headers=headers)
    assert [first.status_code, second.status_code] == [404, 404]


async def test_expired_record_allows_new_execution(
    engine: AsyncEngine, http: httpx.AsyncClient, calls: list[bytes], gate: asyncio.Event
) -> None:
    gate.set()
    headers = key_header()
    await http.post("/api/billing/v1/things", json={}, headers=headers)
    async with engine.begin() as connection:
        await connection.execute(
            text("UPDATE idempotency_requests SET created_at = now() - interval '25 hours'")
        )
    again = await http.post("/api/billing/v1/things", json={}, headers=headers)
    assert "Idempotent-Replayed" not in again.headers
    assert len(calls) == 2


async def test_purge_removes_only_expired_records(
    engine: AsyncEngine, http: httpx.AsyncClient, gate: asyncio.Event
) -> None:
    gate.set()
    await http.post("/api/billing/v1/things", json={}, headers=key_header())
    async with engine.begin() as connection:
        await connection.execute(
            text("UPDATE idempotency_requests SET created_at = now() - interval '25 hours'")
        )
    await http.post("/api/billing/v1/things", json={"fresh": 1}, headers=key_header())
    assert await purge_expired(engine) == 1

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
