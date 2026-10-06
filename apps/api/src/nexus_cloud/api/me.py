"""`GET /api/cloud/v1/me`: konto z tokenu; trasa próby logowania w teście dymnym potoku."""

from typing import Annotated

from fastapi import APIRouter, Depends
from nexus_api_contracts.tokens import TokenClaims
from pydantic import BaseModel

from nexus_cloud import auth

router = APIRouter()


class Me(BaseModel):
    sub: str


@router.get("/me")
def read_me(caller: Annotated[TokenClaims, Depends(auth.require_scope(auth.READ_SCOPE))]) -> Me:
    return Me(sub=caller.sub)
