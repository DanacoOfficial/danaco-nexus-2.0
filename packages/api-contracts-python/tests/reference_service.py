# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/tests/reference_service.py
# Responsibility:   Implements reference_service.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Usługa wzorcowa: najmniejsze API spełniające kontrakty wspólne, dla testu kontraktowego wspólnego (overview.md, załącznik „Konwencje API”)."""

import logging
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from nexus_api_contracts import internal_routes, request_id, tokens
from nexus_api_contracts.auth import AuthConfig, Principal, authenticate
from nexus_api_contracts.problems import ProblemError, internal_error
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

PREFIX = "/api/ref/v1"
ITEMS = {"item-1": "account-1"}
logger = logging.getLogger("reference_service")


class NewItem(BaseModel):
    name: str = Field(min_length=1)


def problem_response(error: ProblemError, request: Request) -> JSONResponse:
    identifier = request.state.request_id
    document = error.document(instance=request.url.path, request_id=identifier)
    headers = {**error.headers(), **request_id.response_headers(identifier)}
    return JSONResponse(document, status_code=error.status, headers=headers)


def install_request_id(app: FastAPI) -> None:
    @app.middleware("http")
    async def attach_request_id(request: Request, call_next):
        request.state.request_id = request_id.resolve_request_id(request.headers)
        response = await call_next(request)
        response.headers.update(request_id.response_headers(request.state.request_id))
        return response


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemError)
    async def on_problem(request: Request, error: ProblemError):
        return problem_response(error, request)

    @app.exception_handler(RequestValidationError)
    async def on_validation(request: Request, error: RequestValidationError):
        details = [
            {"pointer": "/" + "/".join(map(str, e["loc"])), "detail": e["msg"], "code": e["type"]}
            for e in error.errors()
        ]
        return problem_response(
            ProblemError("validation-failed", "Niepoprawne dane żądania.", errors=details), request
        )

    @app.exception_handler(StarletteHTTPException)
    async def on_http_error(request: Request, error: StarletteHTTPException):
        code = "not-found" if error.status_code == 404 else "bad-request"
        return problem_response(ProblemError(code, "Nie znaleziono zasobu."), request)

    @app.exception_handler(Exception)
    async def on_unexpected(request: Request, error: Exception):
        logger.error("błąd nieobsłużony, request_id=%s", request.state.request_id, exc_info=error)
        return problem_response(internal_error(), request)


def claims_dependency(verifier: tokens.TokenVerifier):
    def claims(request: Request) -> tokens.TokenClaims:
        return verifier.verify(tokens.bearer_token(request.headers.get("authorization")))

    return Annotated[tokens.TokenClaims, Depends(claims)]


def install_account_routes(app: FastAPI, caller_type: Any) -> None:
    @app.get(f"{PREFIX}/items/{{item_id}}")
    def read_item(item_id: str, caller: caller_type) -> dict[str, str]:
        tokens.require_scope(caller, "nexus.ref.read")
        if ITEMS.get(item_id) != caller.sub:
            raise ProblemError("not-found", "Nie znaleziono zasobu.")
        return {"id": item_id}

    @app.post(f"{PREFIX}/items", status_code=201)
    def create_item(item: NewItem, caller: caller_type) -> dict[str, str]:
        tokens.require_scope(caller, "nexus.ref.write")
        return {"name": item.name}


def install_restricted_routes(app: FastAPI, caller_type: Any) -> None:
    @app.get(f"{PREFIX}/admin")
    def admin(caller: caller_type) -> dict[str, str]:
        tokens.require_scope(caller, "nexus.ref.admin")
        return {"status": "ok"}

    @app.get(f"{PREFIX}/failure")
    def failure(caller: caller_type) -> None:
        raise RuntimeError("secret-internal-detail")

    @app.get(f"{PREFIX}/premium/report")
    def premium_report(caller: caller_type) -> dict[str, str]:
        if caller.raw.get("plan") == "free":
            raise ProblemError(
                "premium-required", "Ta funkcja wymaga wyższego planu.", reason="plan_without_ai"
            )
        return {"status": "ok"}


def install_internal_routes(app: FastAPI, caller_type: Any, *, unlisted: bool) -> None:
    @app.get(
        f"{PREFIX}/internal/ping",
        openapi_extra={internal_routes.CLIENTS_EXTENSION: ["nexus-platform-service"]},
    )
    def ping(caller: caller_type) -> dict[str, str]:
        tokens.require_scope(caller, "nexus.ref.internal")
        internal_routes.check_client_allowed(["nexus-platform-service"], caller.client_id)
        return {"status": "ok"}

    if unlisted:

        @app.get(f"{PREFIX}/internal/unlisted")
        def unlisted_route(caller: caller_type) -> dict[str, Any]:
            return {}


def install_native_routes(app: FastAPI, verifier: tokens.TokenVerifier) -> None:
    config = AuthConfig(
        app_id="ref",
        verifier=verifier,
        resolve_session=lambda value: None,
        allowed_origins=frozenset(),
    )

    @app.get(f"{PREFIX}/native/whoami")
    def whoami(request: Request) -> dict[str, str | None]:
        principal: Principal = authenticate(request, config)
        return {"sub": principal.sub, "client_id": principal.client_id}


def create_reference_app(
    verifier: tokens.TokenVerifier, *, unlisted_internal_route: bool = False
) -> FastAPI:
    app = FastAPI()
    install_request_id(app)
    install_error_handlers(app)
    caller_type = claims_dependency(verifier)
    install_account_routes(app, caller_type)
    install_restricted_routes(app, caller_type)
    install_internal_routes(app, caller_type, unlisted=unlisted_internal_route)
    install_native_routes(app, verifier)
    return app

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
