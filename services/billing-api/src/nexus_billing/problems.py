# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/problems.py
# Responsibility:   Implements problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odpowiedzi problem+json (RFC 9457) i identyfikator żądania według katalogu platformy."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from nexus_api_contracts import request_id
from nexus_api_contracts.problems import ProblemError, internal_error
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("nexus_billing")


def problem_response(error: ProblemError, request: Request) -> JSONResponse:
    identifier = request.state.request_id
    document = error.document(instance=request.url.path, request_id=identifier)
    headers = {**error.headers(), **request_id.response_headers(identifier)}
    return JSONResponse(document, status_code=error.status, headers=headers)


def install_request_id(app: FastAPI) -> None:
    @app.middleware("http")
    async def attach_request_id(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.request_id = request_id.resolve_request_id(request.headers)
        response = await call_next(request)
        response.headers.update(request_id.response_headers(request.state.request_id))
        return response


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemError)
    async def on_problem(request: Request, error: ProblemError) -> JSONResponse:
        return problem_response(error, request)

    @app.exception_handler(RequestValidationError)
    async def on_validation(request: Request, error: RequestValidationError) -> JSONResponse:
        details = [
            {
                "pointer": "/" + "/".join(map(str, item["loc"])),
                "detail": item["msg"],
                "code": item["type"],
            }
            for item in error.errors()
        ]
        problem = ProblemError("validation-failed", "Niepoprawne dane żądania.", errors=details)
        return problem_response(problem, request)

    @app.exception_handler(StarletteHTTPException)
    async def on_http_error(request: Request, error: StarletteHTTPException) -> JSONResponse:
        if error.status_code == 404:
            problem = ProblemError("not-found", "Nie znaleziono zasobu.")
        else:
            problem = ProblemError("bad-request", "Nieprawidłowe żądanie.")
        return problem_response(problem, request)

    @app.exception_handler(Exception)
    async def on_unexpected(request: Request, error: Exception) -> JSONResponse:
        logger.error("błąd nieobsłużony, request_id=%s", request.state.request_id, exc_info=error)
        return problem_response(internal_error(), request)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
