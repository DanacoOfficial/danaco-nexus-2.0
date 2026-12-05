# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/idempotency.py
# Responsibility:   Implements idempotency.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`Idempotency-Key` (overview.md, załącznik „Konwencje API”, rozdział „Idempotencja (`Idempotency-Key`)”) w tabeli `idempotency_requests`: odpowiedź zapisana na 24 h."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from nexus_api_contracts.idempotency import (
    HEADER,
    IN_PROGRESS_RETRY_SECONDS,
    REPLAYED_HEADER,
    TTL_SECONDS,
)
from nexus_api_contracts.problems import ProblemError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

KEY_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE
)
Handler = Callable[[], Awaitable[tuple[int, Any]]]

_DROP_EXPIRED = text(
    """
    DELETE FROM idempotency_requests
    WHERE caller = :caller AND method_path = :method_path AND key = :key
      AND created_at < now() - make_interval(secs => :ttl)
    """
)
_RESERVE = text(
    """
    INSERT INTO idempotency_requests (caller, method_path, key, request_hash, status)
    VALUES (:caller, :method_path, :key, :request_hash, 'in_progress')
    ON CONFLICT DO NOTHING
    RETURNING key
    """
)
_FIND = text(
    """
    SELECT request_hash, status, status_code, response FROM idempotency_requests
    WHERE caller = :caller AND method_path = :method_path AND key = :key
    """
)
_COMPLETE = text(
    """
    UPDATE idempotency_requests SET status = 'done', status_code = :status_code,
        response = CAST(:response AS jsonb)
    WHERE caller = :caller AND method_path = :method_path AND key = :key
    """
)
_RELEASE = text(
    "DELETE FROM idempotency_requests WHERE caller = :caller AND method_path = :method_path AND key = :key"
)
_PURGE = text(
    "DELETE FROM idempotency_requests WHERE created_at < now() - make_interval(secs => :ttl)"
)


@dataclass(frozen=True)
class Reservation:
    caller: str
    method_path: str
    key: str

    def parameters(self) -> dict[str, str]:
        return {"caller": self.caller, "method_path": self.method_path, "key": self.key}


def _invalid_key(code: str, detail: str) -> ProblemError:
    return ProblemError(
        "validation-failed",
        detail,
        errors=[{"pointer": f"#/header/{HEADER}", "detail": detail, "code": code}],
    )


def validated_key(value: str | None, *, required: bool) -> str | None:
    if value is None:
        if required:
            raise _invalid_key(
                "idempotency_key_required", "Nagłówek Idempotency-Key jest wymagany."
            )
        return None
    if not KEY_PATTERN.fullmatch(value):
        raise _invalid_key(
            "idempotency_key_invalid", "Idempotency-Key musi być identyfikatorem UUID."
        )
    return value.lower()


async def purge_expired(engine: AsyncEngine, ttl: int = TTL_SECONDS) -> int:
    async with engine.begin() as connection:
        result = await connection.execute(_PURGE, {"ttl": ttl})
    return result.rowcount


async def execute_idempotent(
    engine: AsyncEngine,
    request: Request,
    *,
    caller: str,
    handler: Handler,
    required: bool = True,
    ttl: int = TTL_SECONDS,
) -> JSONResponse:
    """Wykonuje `handler` raz na klucz; powtórka daje zapisaną odpowiedź z `Idempotent-Replayed`."""
    key = validated_key(request.headers.get(HEADER), required=required)
    if key is None:
        status_code, body = await handler()
        return JSONResponse(body, status_code=status_code)
    reservation = Reservation(caller, f"{request.method.upper()} {request.url.path}", key)
    fingerprint = hashlib.sha256(await request.body()).hexdigest()
    replay = await _reserve(engine, reservation, fingerprint, ttl)
    if replay is not None:
        return replay
    try:
        status_code, body = await handler()
    except BaseException:
        await _release(engine, reservation)
        raise
    await _complete(engine, reservation, status_code, body)
    return JSONResponse(body, status_code=status_code)


async def _reserve(
    engine: AsyncEngine, reservation: Reservation, fingerprint: str, ttl: int
) -> JSONResponse | None:
    parameters = {**reservation.parameters(), "request_hash": fingerprint, "ttl": ttl}
    async with engine.begin() as connection:
        await connection.execute(_DROP_EXPIRED, parameters)
        inserted = (await connection.execute(_RESERVE, parameters)).first()
        if inserted is not None:
            return None
        existing = (await connection.execute(_FIND, reservation.parameters())).first()
    if existing is None:
        return await _reserve(engine, reservation, fingerprint, ttl)
    if existing.request_hash != fingerprint:
        raise ProblemError(
            "idempotency-key-reused",
            "Ten klucz idempotencji został już użyty z inną treścią żądania.",
        )
    if existing.status != "done":
        raise ProblemError(
            "conflict",
            "Żądanie z tym kluczem jest jeszcze przetwarzane.",
            conflict="idempotency_in_progress",
            retry_after_seconds=IN_PROGRESS_RETRY_SECONDS,
        )
    return JSONResponse(
        existing.response, status_code=existing.status_code, headers={REPLAYED_HEADER: "true"}
    )


async def _complete(
    engine: AsyncEngine, reservation: Reservation, status_code: int, body: Any
) -> None:
    parameters = {
        **reservation.parameters(),
        "status_code": status_code,
        "response": json.dumps(body),
    }
    async with engine.begin() as connection:
        await connection.execute(_COMPLETE, parameters)


async def _release(engine: AsyncEngine, reservation: Reservation) -> None:
    async with engine.begin() as connection:
        await connection.execute(_RELEASE, reservation.parameters())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
