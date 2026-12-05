# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/src/nexus_identity/problems.py
# Responsibility:   Implements problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odpowiedzi błędów w formacie RFC 9457 (`application/problem+json`)."""

from __future__ import annotations

import uuid
from typing import cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM_MEDIA_TYPE = "application/problem+json"
TYPE_BASE = "https://danaco-nexus.pl/problems/"
REQUEST_ID_HEADER = "X-Request-Id"
CATALOG = {
    400: ("bad-request", "Nieprawidłowe żądanie"),
    403: ("forbidden", "Brak uprawnienia do tej operacji"),
    404: ("not-found", "Nie znaleziono"),
    405: ("bad-request", "Nieprawidłowe żądanie"),
    422: ("validation-failed", "Niepoprawne dane"),
    500: ("internal-error", "Wystąpił błąd. Spróbuj ponownie"),
}
DETAILS = {
    403: "Ta operacja nie jest dostępna w tym miejscu.",
    404: "Nie ma takiego zasobu.",
    405: "Ta metoda nie jest obsługiwana dla tego adresu.",
    422: "Żądanie nie spełnia opisu API.",
}


def request_id(request: Request) -> str:
    return request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())


def problem(request: Request, status: int) -> JSONResponse:
    kind, title = CATALOG.get(status, CATALOG[500])
    body: dict[str, object] = {
        "type": f"{TYPE_BASE}{kind}",
        "title": title,
        "status": status,
        "instance": request.url.path,
        "request_id": request_id(request),
    }
    if status in DETAILS:
        body["detail"] = DETAILS[status]
    return JSONResponse(body, status_code=status, media_type=PROBLEM_MEDIA_TYPE)


async def _http_error(request: Request, error: Exception) -> JSONResponse:
    return problem(request, cast(StarletteHTTPException, error).status_code)


async def _validation_error(request: Request, _: Exception) -> JSONResponse:
    return problem(request, 422)


async def _unhandled_error(request: Request, _: Exception) -> JSONResponse:
    return problem(request, 500)


def install_problem_handlers(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(Exception, _unhandled_error)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
