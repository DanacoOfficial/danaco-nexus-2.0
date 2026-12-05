# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/me.py
# Responsibility:   Implements me.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
