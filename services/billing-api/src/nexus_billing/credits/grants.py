# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/credits/grants.py
# Responsibility:   Implements grants.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Przydziały kredytów: plan, odnowienie, doładowanie i bilans otwarcia.

Przydziału startowego nie ma (decyzja o braku przydziału startowego `start`): konto z planem z AI
dostaje przydział `plan` za pierwszą
opłaconą fakturę, a plan bez kredytów okresu (`credits_per_period` puste lub 0) nie księguje nic.
Idempotencję daje identyfikator obiektu Stripe (`in_…` faktury, `cs_…` sesji płatności).
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncConnection

from nexus_billing.credits.ledger import Entry, Posting, Reason, RefType, book, lock_balance

CREDITS_PER_PLN = 30
MINOR_UNITS_PER_PLN = 100
DEFAULT_PLAN_CREDIT_CAP_PERIODS = 2


def top_up_credits(amount_minor: int) -> int:
    """Funkcja zwraca kredyty za doładowanie: `amount_minor × 30 / 100`, zaokrąglone w dół do całych
    kredytów."""
    if amount_minor <= 0:
        raise ValueError("kwota doładowania musi być dodatnia")
    return amount_minor * CREDITS_PER_PLN // MINOR_UNITS_PER_PLN


async def grant_plan(
    connection: AsyncConnection,
    account: uuid.UUID,
    *,
    credits_per_period: int | None,
    invoice_id: str,
    plan_code: str,
) -> Entry | None:
    if not credits_per_period:
        return None
    return await book(
        connection,
        Posting(
            account=account,
            delta=credits_per_period,
            reason=Reason.PLAN,
            description=f"Przydział planu {plan_code}",
            ref_type=RefType.STRIPE,
            ref_id=invoice_id,
            stripe_object_id=invoice_id,
            details={"plan_code": plan_code},
        ),
    )


async def grant_renewal(
    connection: AsyncConnection,
    account: uuid.UUID,
    *,
    credits_per_period: int | None,
    invoice_id: str,
    plan_code: str,
    cap_periods: int | None = DEFAULT_PLAN_CREDIT_CAP_PERIODS,
) -> Entry | None:
    """Dopisuje przydział okresu; saldo po odnowieniu nie przekracza `cap_periods ×
    credits_per_period`.

    Granica (kumulacja kredytów z planu) ogranicza tylko odnowienie; doładowania nie mają granicy.
    Powtórzenie tej samej faktury zwraca wpis bez zmian, także gdy granica obcięłaby przydział.
    """
    if not credits_per_period:
        return None
    amount = credits_per_period
    if cap_periods is not None:
        balance = await lock_balance(connection, account)
        amount = min(amount, max(0, cap_periods * credits_per_period - balance))
    return await book(
        connection,
        Posting(
            account=account,
            delta=amount,
            reason=Reason.RENEWAL,
            description=f"Odnowienie planu {plan_code}",
            ref_type=RefType.STRIPE,
            ref_id=invoice_id,
            stripe_object_id=invoice_id,
            details={"plan_code": plan_code, "full_amount": credits_per_period},
        ),
    )


async def grant_top_up(
    connection: AsyncConnection,
    account: uuid.UUID,
    *,
    amount_minor: int,
    checkout_session_id: str,
) -> Entry:
    return await book(
        connection,
        Posting(
            account=account,
            delta=top_up_credits(amount_minor),
            reason=Reason.TOP_UP,
            description="Doładowanie kredytów",
            ref_type=RefType.STRIPE,
            ref_id=checkout_session_id,
            stripe_object_id=checkout_session_id,
            details={"amount_minor": amount_minor},
        ),
    )


async def grant_opening_balance(
    connection: AsyncConnection, account: uuid.UUID, *, balance: int
) -> Entry:
    """Bilans otwarcia z migracji: jeden wpis na konto, powtórzenie nic nie zmienia."""
    if balance < 0:
        raise ValueError("bilans otwarcia nie może być ujemny")
    return await book(
        connection,
        Posting(
            account=account,
            delta=balance,
            reason=Reason.OPENING_BALANCE,
            description="Bilans otwarcia z migracji",
            ref_type=RefType.MIGRATION,
            ref_id=str(account),
        ),
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
