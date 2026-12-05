# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/migration_import/routes.py
# Responsibility:   Implements routes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Router tras importu na porcie wewnętrznym; wołany tokenem klienta migracji (zakres wewnętrzny)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import APIRouter, Depends, Request
from nexus_api_contracts.problems import ProblemError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from nexus_billing.auth.tokens import service_caller
from nexus_billing.migration_import import (
    credits,
    funnel,
    stripe_events,
    stripe_metadata,
    subscriptions,
    summary,
)
from nexus_billing.migration_import.outcome import MAX_BATCH, ImportOutcome
from nexus_billing.migration_import.schemas import (
    Batch,
    FunnelBatch,
    LedgerHistoryRecord,
    OpeningBalanceRecord,
    StripeEventRecord,
    StripeMetadataRequest,
    SubscriptionRecord,
)

IMPORT_CLIENTS = ["nexus-platform-migrations-service"]
PREFIX = "/api/billing/v1/internal/import"
EXTRA: dict[str, Any] = {"x-nexus-clients": IMPORT_CLIENTS}

Work = Callable[[AsyncConnection], Awaitable[ImportOutcome]]

router = APIRouter(
    prefix=PREFIX,
    tags=["import"],
    dependencies=[Depends(service_caller(*IMPORT_CLIENTS))],
)


async def run_import(engine: AsyncEngine, work: Work, *, dry_run: bool) -> dict[str, Any]:
    """Wykonuje wsad w jednej transakcji; przy `dry_run` zapis jest cofany, wynik ten sam."""
    async with engine.connect() as connection:
        transaction = await connection.begin()
        try:
            outcome = await work(connection)
        except BaseException:
            await transaction.rollback()
            raise
        if dry_run:
            await transaction.rollback()
        else:
            await transaction.commit()
    return outcome.document(dry_run=dry_run)


@router.post("/subscriptions", openapi_extra=EXTRA)
async def post_subscriptions(request: Request, batch: Batch[SubscriptionRecord]) -> dict[str, Any]:
    return await run_import(
        request.app.state.engine,
        lambda connection: subscriptions.import_subscriptions(connection, batch.items),
        dry_run=batch.dry_run,
    )


@router.post("/credit-opening-balances", openapi_extra=EXTRA)
async def post_opening_balances(
    request: Request, batch: Batch[OpeningBalanceRecord]
) -> dict[str, Any]:
    return await run_import(
        request.app.state.engine,
        lambda connection: credits.import_opening_balances(connection, batch.items),
        dry_run=batch.dry_run,
    )


@router.post("/credit-ledger-history", openapi_extra=EXTRA)
async def post_ledger_history(
    request: Request, batch: Batch[LedgerHistoryRecord]
) -> dict[str, Any]:
    return await run_import(
        request.app.state.engine,
        lambda connection: credits.import_ledger_history(connection, batch.items),
        dry_run=batch.dry_run,
    )


@router.post("/stripe-events", openapi_extra=EXTRA)
async def post_stripe_events(request: Request, batch: Batch[StripeEventRecord]) -> dict[str, Any]:
    return await run_import(
        request.app.state.engine,
        lambda connection: stripe_events.import_stripe_events(connection, batch.items),
        dry_run=batch.dry_run,
    )


@router.post("/funnel", openapi_extra=EXTRA)
async def post_funnel(request: Request, batch: FunnelBatch) -> dict[str, Any]:
    if batch.size() > MAX_BATCH:
        detail = f"Wsad lejka ma więcej niż {MAX_BATCH} rekordów."
        raise ProblemError(
            "validation-failed",
            detail,
            errors=[{"pointer": "#/body", "detail": detail, "code": "batch_too_large"}],
        )
    return await run_import(
        request.app.state.engine,
        lambda connection: funnel.import_funnel(connection, batch),
        dry_run=batch.dry_run,
    )


@router.post("/stripe-metadata", openapi_extra=EXTRA)
async def post_stripe_metadata(request: Request, body: StripeMetadataRequest) -> dict[str, Any]:
    return await stripe_metadata.write_metadata(
        request.app.state.engine, request.app.state.stripe, body.accounts, dry_run=body.dry_run
    )


@router.get("/summary", openapi_extra=EXTRA)
async def get_summary(request: Request) -> dict[str, Any]:
    async with request.app.state.engine.connect() as connection:
        return await summary.build_summary(connection)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
