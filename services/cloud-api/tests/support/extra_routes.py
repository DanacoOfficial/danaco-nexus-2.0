# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/support/extra_routes.py
# Responsibility:   Implements extra_routes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy wyłącznie testowe: przypadki kontraktu wspólnego, których usługa jeszcze nie ma w kodzie."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.tokens import TokenClaims
from pydantic import BaseModel, Field

from nexus_cloud import auth
from nexus_cloud.request_context import current_request_id

OWNER = "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b"
INTERNAL_CLIENT = "nexus-mail-service"
EXCEPTION_MARKER = "wewnetrzny-szczegol-wyjatku"

dependency, openapi_extra = auth.internal_client([INTERNAL_CLIENT])


class NewItem(BaseModel):
    name: str = Field(min_length=1)


def user_routes() -> APIRouter:
    router = APIRouter()
    reader = Annotated[TokenClaims, Depends(auth.require_scope(auth.READ_SCOPE))]
    writer = Annotated[TokenClaims, Depends(auth.require_scope(auth.WRITE_SCOPE))]

    @router.get("/test-items/{item_id}")
    def read_item(item_id: str, caller: reader) -> dict[str, str]:
        if item_id != "item-1" or caller.sub != OWNER:
            raise ProblemError("not-found", "Nie znaleziono zasobu.")
        return {"id": item_id}

    @router.post("/test-items", status_code=201)
    def create_item(item: NewItem, caller: writer) -> dict[str, str]:
        return {"name": item.name}

    @router.get("/test-failure")
    def failure(caller: reader) -> None:
        raise RuntimeError(EXCEPTION_MARKER)

    @router.get("/test-bad-request")
    def bad_request() -> None:
        raise HTTPException(status_code=400)

    @router.get("/test-request-id")
    def request_id_in_handler() -> dict[str, str | None]:
        return {"request_id": current_request_id()}

    return router


def internal_routes(listed: bool = True) -> APIRouter:
    router = APIRouter()
    caller = Annotated[TokenClaims, Depends(dependency)]
    extra: dict[str, Any] = openapi_extra if listed else {}

    @router.get("/test-ping", openapi_extra=extra)
    def ping(who: caller) -> dict[str, str]:
        return {"client": who.client_id or ""}

    return router

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
