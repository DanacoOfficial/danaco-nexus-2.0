# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/src/home_api/problems.py
# Responsibility:   Implements problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from home_api.request_id import REQUEST_ID_HEADER, current_request_id

PROBLEM_MEDIA_TYPE = "application/problem+json"
TYPE_BASE_URL = "https://danaco-nexus.pl/problemy/"

# Stała zawiera typy i tytuły według katalogu błędów platformy (contracts/problems.json).
PROBLEM_TYPES: dict[int, tuple[str, str]] = {
    403: ("forbidden", "Brak uprawnienia do tej operacji"),
    404: ("not-found", "Nie znaleziono"),
    422: ("validation-failed", "Niepoprawne dane"),
    500: ("internal-error", "Wystąpił błąd. Spróbuj ponownie"),
    503: ("service-unavailable", "Usługa chwilowo niedostępna"),
}
FALLBACK_TYPE = ("bad-request", "Nieprawidłowe żądanie")


def problem_response(
    request: Request,
    status: int,
    detail: str,
    extensions: dict[str, Any] | None = None,
) -> JSONResponse:
    type_name, title = PROBLEM_TYPES.get(status, FALLBACK_TYPE)
    request_id = current_request_id(request)
    body: dict[str, Any] = {
        "type": f"{TYPE_BASE_URL}{type_name}",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "request_id": request_id,
        **(extensions or {}),
    }
    return JSONResponse(
        body,
        status_code=status,
        media_type=PROBLEM_MEDIA_TYPE,
        headers={REQUEST_ID_HEADER: request_id},
    )


def _http_detail(status: int) -> str:
    details = {
        403: "Nie masz uprawnień do tej operacji.",
        404: "Nie znaleziono żądanego zasobu.",
    }
    return details.get(status, HTTPStatus(status).phrase)


async def _handle_http_exception(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    return problem_response(request, exc.status_code, _http_detail(exc.status_code))


async def _handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = [
        {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
        for error in exc.errors()
    ]
    return problem_response(
        request, 422, "Sprawdź poprawność wprowadzonych danych.", {"errors": errors}
    )


async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    return problem_response(request, 500, "Spróbuj ponownie za chwilę.")


def register_problem_handlers(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
