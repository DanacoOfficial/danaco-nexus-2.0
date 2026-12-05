# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/catalog/api.py
# Responsibility:   Implements api.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`GET /api/billing/v1/catalog`: publiczny cennik bez liczb kredytów i bez danych konta."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from nexus_billing.catalog.price_check import PriceVerification
from nexus_billing.catalog.service import CatalogService

CACHE_CONTROL = "public, max-age=60"

router = APIRouter()


class PlanView(BaseModel):
    code: str
    name: str
    group: str
    price_month_minor: int
    price_year_minor: int
    sellable: bool
    featured: bool
    includes: list[str]
    applications: list[str]
    services: list[str]
    limits: dict[str, int | bool]


class CatalogView(BaseModel):
    catalog_version: str
    currency: str
    vat_rate: int
    prices_net: bool
    year_months: int
    plans: list[PlanView]
    top_up_amounts_minor: list[int]
    top_up_ai_plans_only: bool


def catalog_service(request: Request) -> CatalogService:
    service: CatalogService = request.app.state.catalog
    return service


def build_view(service: CatalogService, verification: PriceVerification) -> CatalogView:
    catalog = service.catalog
    compiled: dict[str, Any] = {plan["code"]: plan for plan in service.compiled["plans"]}
    return CatalogView(
        catalog_version=catalog.version,
        currency=catalog.currency,
        vat_rate=catalog.vat_rate,
        prices_net=True,
        year_months=catalog.year_months,
        plans=[
            PlanView(
                code=plan.code,
                name=plan.name,
                group=plan.group,
                price_month_minor=plan.month_minor,
                price_year_minor=plan.year_minor,
                sellable=verification.sellable[plan.code],
                featured=plan.featured,
                includes=list(plan.includes),
                applications=list(plan.applications),
                services=list(plan.services),
                limits=compiled[plan.code]["limits"],
            )
            for plan in catalog.plans
        ],
        top_up_amounts_minor=list(catalog.top_up_amounts_minor),
        top_up_ai_plans_only=catalog.top_up_ai_plans_only,
    )


@router.get("/api/billing/v1/catalog", response_model=CatalogView, tags=["catalog"])
async def get_catalog(
    response: Response, service: Annotated[CatalogService, Depends(catalog_service)]
) -> CatalogView:
    response.headers["Cache-Control"] = CACHE_CONTROL
    return build_view(service, await service.verification())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
