# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-api/src/agent_api_process/errors.py
# Responsibility:   Implements errors.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Odpowiedzi błędów `application/problem+json` (RFC 9457) z katalogu `problems.json`.

Trasy pakietu `nexus_agent_api` zgłaszają `HTTPException` z kodem i opisem po polsku; obsługa
zamienia je na typ problemu z katalogu, zachowując kod HTTP i opis.
"""

import logging
from collections.abc import Callable
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from nexus_api_contracts import request_id
from nexus_api_contracts.problems import ProblemError, internal_error
from starlette.exceptions import HTTPException as StarletteHTTPException

LOGGER = logging.getLogger("agent_api_process.errors")

_BY_STATUS: dict[int, tuple[str, dict[str, Any]]] = {
    401: ("authentication-required", {"reason": "token_invalid"}),
    402: ("insufficient-credits", {}),
    403: ("forbidden", {"reason": "scope"}),
    404: ("not-found", {}),
    405: ("not-found", {}),
    409: ("conflict", {"conflict": "state"}),
    413: ("payload-too-large", {}),
    415: ("unsupported-media-type", {}),
    422: ("validation-failed", {}),
    429: ("too-many-requests", {"limit_scope": "account"}),
    503: ("service-unavailable", {}),
}
_DEFAULT_DETAIL = {404: "Nie znaleziono zasobu.", 405: "Nie znaleziono zasobu."}


def problem_for_status(status: int, detail: object) -> ProblemError:
    """Funkcja zwraca problem katalogu dla kodu `HTTPException`; nieznany kod 4xx to
    `bad-request`."""
    code, extensions = _BY_STATUS.get(status, ("bad-request", {}))
    text = detail if isinstance(detail, str) and detail else _DEFAULT_DETAIL.get(status, "")
    return ProblemError(code, text or "Niepoprawne żądanie.", **extensions)


def problem_response(error: ProblemError, request: Request) -> JSONResponse:
    metrics = getattr(request.app.state, "metrics", None)
    if metrics is not None:
        metrics.record_problem(error.code, str(error.extensions.get("reason") or ""))
    identifier = request.state.request_id
    document = error.document(instance=request.url.path, request_id=identifier)
    headers = {**error.headers(), **request_id.response_headers(identifier)}
    return JSONResponse(
        document,
        status_code=error.status,
        headers=headers,
        media_type="application/problem+json",
    )


def install_error_handlers(app: FastAPI) -> None:
    handlers: dict[type[Exception], Callable[..., Any]] = {}

    async def on_problem(request: Request, error: ProblemError) -> JSONResponse:
        return problem_response(error, request)

    async def on_validation(request: Request, error: RequestValidationError) -> JSONResponse:
        details = [
            {"pointer": "/" + "/".join(map(str, item["loc"])), "detail": item["msg"]}
            for item in error.errors()
        ]
        problem = ProblemError("validation-failed", "Niepoprawne dane żądania.", errors=details)
        return problem_response(problem, request)

    async def on_http_error(request: Request, error: StarletteHTTPException) -> JSONResponse:
        return problem_response(problem_for_status(error.status_code, error.detail), request)

    async def on_unexpected(request: Request, error: Exception) -> JSONResponse:
        LOGGER.error("błąd nieobsłużony, request_id=%s", request.state.request_id, exc_info=error)
        return problem_response(internal_error(), request)

    handlers[ProblemError] = on_problem
    handlers[RequestValidationError] = on_validation
    handlers[StarletteHTTPException] = on_http_error
    handlers[Exception] = on_unexpected
    for kind, handler in handlers.items():
        app.add_exception_handler(kind, handler)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
