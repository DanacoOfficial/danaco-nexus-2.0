"""Księga kredytów: saldo konta rozliczeniowego i dopisywane ruchy w jednej transakcji.

Każdy zapis zakłada wiersz salda (`INSERT … ON CONFLICT DO NOTHING`), blokuje go
(`SELECT … FOR UPDATE`) i dopiero potem czyta oraz zmienia saldo, dzięki czemu równoległe
pierwsze operacje świeżego konta nie kończą się błędem unikalności.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from sqlalchemy import RowMapping, text
from sqlalchemy.ext.asyncio import AsyncConnection


class Reason(StrEnum):
    OPENING_BALANCE = "opening_balance"
    PLAN = "plan"
    RENEWAL = "renewal"
    TEST_ACCOUNT = "test_account"
    TOP_UP = "top_up"
    CHARGE = "charge"
    CORRECTION = "correction"


class RefType(StrEnum):
    RUN = "run"
    TASK = "task"
    TOOL = "tool"
    QUICK_ACTION = "quick_action"
    STRIPE = "stripe"
    MIGRATION = "migration"


class KeyReuseError(Exception):
    """Ten sam klucz idempotencji albo obiekt Stripe wskazuje wpis innego konta lub innej treści."""


@dataclass(frozen=True)
class Posting:
    """Żądany ruch: dodatni `delta` to przydział, ujemny to obciążenie."""

    account: uuid.UUID
    delta: int
    reason: Reason
    description: str
    actor: uuid.UUID | None = None
    service: str | None = None
    ref_type: RefType | None = None
    ref_id: str | None = None
    reservation_id: uuid.UUID | None = None
    idempotency_key: uuid.UUID | None = None
    stripe_object_id: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Entry:
    id: uuid.UUID
    account: uuid.UUID
    delta: int
    balance_after: int
    unpaid: int
    reason: Reason
    replayed: bool


_ENSURE_BALANCE = text(
    "INSERT INTO credit_balances (billing_account_sub) VALUES (:account) ON CONFLICT DO NOTHING"
)
_LOCK_BALANCE = text(
    "SELECT balance FROM credit_balances WHERE billing_account_sub = :account FOR UPDATE"
)
_FIND_BY_KEY = text(
    """
    SELECT id, billing_account_sub, delta, balance_after, unpaid, reason, reservation_id
    FROM credit_ledger
    WHERE (CAST(:idempotency_key AS uuid) IS NOT NULL AND idempotency_key = :idempotency_key)
       OR (CAST(:stripe_object_id AS text) IS NOT NULL AND stripe_object_id = :stripe_object_id)
    """
)
_FIND_OPENING = text(
    """
    SELECT id, billing_account_sub, delta, balance_after, unpaid, reason, reservation_id
    FROM credit_ledger WHERE billing_account_sub = :account AND reason = 'opening_balance'
    """
)
_UPDATE_BALANCE = text(
    """
    UPDATE credit_balances
    SET balance = balance + :delta, granted = granted + :granted, used = used + :used,
        updated_at = now()
    WHERE billing_account_sub = :account
    """
)
_INSERT_ENTRY = text(
    """
    INSERT INTO credit_ledger (
        id, billing_account_sub, actor_sub, delta, balance_after, reason, description, service,
        ref_type, ref_id, reservation_id, idempotency_key, stripe_object_id, unpaid, details
    ) VALUES (
        :id, :account, :actor, :delta, :balance_after, :reason, :description, :service,
        :ref_type, :ref_id, :reservation_id, :idempotency_key, :stripe_object_id, :unpaid,
        CAST(:details AS jsonb)
    )
    """
)


async def ensure_balance(connection: AsyncConnection, account: uuid.UUID) -> None:
    await connection.execute(_ENSURE_BALANCE, {"account": account})


async def lock_balance(connection: AsyncConnection, account: uuid.UUID) -> int:
    """Zakłada wiersz salda, jeśli go nie ma, blokuje go do końca transakcji i zwraca saldo."""
    await ensure_balance(connection, account)
    result = await connection.execute(_LOCK_BALANCE, {"account": account})
    return int(result.scalar_one())


def _entry(row: RowMapping, *, replayed: bool) -> Entry:
    return Entry(
        id=row["id"],
        account=row["billing_account_sub"],
        delta=row["delta"],
        balance_after=row["balance_after"],
        unpaid=row["unpaid"],
        reason=Reason(row["reason"]),
        replayed=replayed,
    )


async def _find_existing(connection: AsyncConnection, posting: Posting) -> Entry | None:
    if posting.reason is Reason.OPENING_BALANCE:
        result = await connection.execute(_FIND_OPENING, {"account": posting.account})
    elif posting.idempotency_key is not None or posting.stripe_object_id is not None:
        result = await connection.execute(
            _FIND_BY_KEY,
            {
                "idempotency_key": posting.idempotency_key,
                "stripe_object_id": posting.stripe_object_id,
            },
        )
    else:
        return None
    row = result.mappings().first()
    if row is None:
        return None
    if row["billing_account_sub"] != posting.account:
        raise KeyReuseError("klucz wskazuje wpis innego konta rozliczeniowego")
    return _entry(row, replayed=True)


def _applied(delta: int, balance: int) -> tuple[int, int]:
    """Zwraca (delta zaksięgowana, nadwyżka kosztu ponad saldo); saldo nie schodzi poniżej zera."""
    if delta >= 0:
        return delta, 0
    charged = min(-delta, balance)
    return -charged, -delta - charged


async def book(connection: AsyncConnection, posting: Posting) -> Entry:
    """Księguje ruch w transakcji wołającego; powtórzenie tego samego klucza zwraca wpis bez zmian."""
    balance = await lock_balance(connection, posting.account)
    existing = await _find_existing(connection, posting)
    if existing is not None:
        return existing
    delta, unpaid = _applied(posting.delta, balance)
    entry_id = uuid.uuid4()
    await connection.execute(
        _UPDATE_BALANCE,
        {
            "account": posting.account,
            "delta": delta,
            "granted": max(delta, 0),
            "used": max(-delta, 0),
        },
    )
    await connection.execute(
        _INSERT_ENTRY,
        {
            "id": entry_id,
            "account": posting.account,
            "actor": posting.actor,
            "delta": delta,
            "balance_after": balance + delta,
            "reason": posting.reason.value,
            "description": posting.description,
            "service": posting.service,
            "ref_type": posting.ref_type.value if posting.ref_type else None,
            "ref_id": posting.ref_id,
            "reservation_id": posting.reservation_id,
            "idempotency_key": posting.idempotency_key,
            "stripe_object_id": posting.stripe_object_id,
            "unpaid": unpaid,
            "details": json.dumps(posting.details),
        },
    )
    return Entry(entry_id, posting.account, delta, balance + delta, unpaid, posting.reason, False)
