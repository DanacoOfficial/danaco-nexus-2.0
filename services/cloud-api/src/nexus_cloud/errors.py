# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/errors.py
# Responsibility:   Implements errors.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Błędy `application/problem+json` z katalogu `problems.json` i ich obsługa w FastAPI.

Katalog zgodnie z rozdziałem „Katalog typów błędów (RFC 9457)” w overview.md.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from nexus_api_contracts import request_id
from nexus_api_contracts.problems import ProblemError, internal_error
from starlette.exceptions import HTTPException as StarletteHTTPException

LOGGER = logging.getLogger("nexus_cloud.errors")
NOT_FOUND_STATUSES = (404, 405)


def problem_response(error: ProblemError, request: Request) -> JSONResponse:
    identifier = request.state.request_id
    document = error.document(instance=request.url.path, request_id=identifier)
    headers = {**error.headers(), **request_id.response_headers(identifier)}
    return JSONResponse(document, status_code=error.status, headers=headers)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemError)
    async def on_problem(request: Request, error: ProblemError) -> JSONResponse:
        return problem_response(error, request)

    @app.exception_handler(RequestValidationError)
    async def on_validation(request: Request, error: RequestValidationError) -> JSONResponse:
        details = [
            {"pointer": "/" + "/".join(map(str, item["loc"])), "detail": item["msg"]}
            for item in error.errors()
        ]
        return problem_response(
            ProblemError("validation-failed", "Niepoprawne dane żądania.", errors=details), request
        )

    @app.exception_handler(StarletteHTTPException)
    async def on_http_error(request: Request, error: StarletteHTTPException) -> JSONResponse:
        if error.status_code in NOT_FOUND_STATUSES:
            problem = ProblemError("not-found", "Nie znaleziono zasobu.")
        else:
            problem = ProblemError("bad-request", "Niepoprawne żądanie.")
        return problem_response(problem, request)

    @app.exception_handler(Exception)
    async def on_unexpected(request: Request, error: Exception) -> JSONResponse:
        LOGGER.error("błąd nieobsłużony, request_id=%s", request.state.request_id, exc_info=error)
        return problem_response(internal_error(), request)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
