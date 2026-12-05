# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/problems.py
# Responsibility:   Implements problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odpowiedzi błędów w formacie RFC 9457 (`application/problem+json`)."""

from __future__ import annotations

from typing import cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

UNPROCESSABLE_STATUS = 422
PROBLEM_MEDIA_TYPE = "application/problem+json"
TITLES = {
    404: "Nie znaleziono zasobu",
    405: "Metoda niedozwolona",
    422: "Nieprawidłowe dane żądania",
    500: "Błąd wewnętrzny",
}


def problem(status: int, detail: str | None = None) -> JSONResponse:
    title = TITLES.get(status, "Błąd")
    body: dict[str, object] = {"type": "about:blank", "title": title, "status": status}
    if detail:
        body["detail"] = detail
    return JSONResponse(body, status_code=status, media_type=PROBLEM_MEDIA_TYPE)


async def _http_error(_: Request, error: Exception) -> JSONResponse:
    return problem(cast(StarletteHTTPException, error).status_code)


async def _validation_error(_: Request, __: Exception) -> JSONResponse:
    return problem(UNPROCESSABLE_STATUS, "Żądanie nie spełnia opisu API.")


def install_problem_handlers(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
