# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/account_lifecycle.py
# Responsibility:   Implements account_lifecycle.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Cykl życia konta na szynie: usunięcie (`identity.account.deleted`) i eksport danych
(`identity.account.export_requested`) z potwierdzeniem w `nexus-identity`.

Moduł dostarcza handlery dla `Consumer` grupy `<id>.events`. Usunięcie jest idempotentne po
`deletion_id` (tabela `account_lifecycle_runs` składnika): ponowna publikacja z nowym `id`
koperty nie usuwa danych drugi raz, a jedynie powtarza potwierdzenie.
"""

import base64
import hashlib
from collections.abc import Awaitable, Callable, Mapping
from typing import Any, Protocol

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_events.consumer import Handler, after_commit
from nexus_events.tables import account_lifecycle_runs as runs

DELETED = "identity.account.deleted"
EXPORT_REQUESTED = "identity.account.export_requested"
DELETION_RESULT = "deleted"

DeletionHandler = Callable[[AsyncSession, str], Awaitable[Mapping[str, int]]]
ExportBuilder = Callable[[AsyncSession, str, str], Awaitable[bytes]]


class IdentityReceipts(Protocol):
    """Funkcja wysyła potwierdzenie usunięcia przez klienta tras wewnętrznych `nexus-identity`
    (token usługi,
    `Idempotency-Key`)."""

    async def send_deletion_receipt(
        self, subject: str, component: str, deletion_id: str, result: str, counts: Mapping[str, int]
    ) -> None: ...

    async def send_export_part(
        self, export_id: str, component: str, archive: bytes, digest: str
    ) -> None: ...


def repr_digest(archive: bytes) -> str:
    """Funkcja zwraca nagłówek `Repr-Digest` (RFC 9530) dla części eksportu."""
    return f"sha-256=:{base64.b64encode(hashlib.sha256(archive).digest()).decode()}:"


def _require_session(session: AsyncSession | None) -> AsyncSession:
    if session is None:
        raise RuntimeError("cykl życia konta wymaga transakcji bazy składnika")
    return session


async def _recorded_counts(session: AsyncSession, deletion_id: str) -> Mapping[str, int] | None:
    return await session.scalar(
        sa.select(runs.c.counts).where(runs.c.deletion_id == deletion_id).with_for_update()
    )


def on_deleted(
    component: str,
    delete_account_data: DeletionHandler,
    receipts: IdentityReceipts,
) -> Handler:
    """Handler `identity.account.deleted`: usuwa dane konta i potwierdza po trwałym skutku.

    `delete_account_data(session, sub)` zwraca liczby usuniętych obiektów (`counts`); dla konta
    nieznanego składnikowi ma zwrócić zera po własnym sprawdzeniu braku danych. Potwierdzenie
    wychodzi po `COMMIT`, a błąd magazynu (wyjątek) oznacza brak potwierdzenia i brak `XACK`.
    """

    async def handler(envelope: dict[str, Any], session: AsyncSession | None) -> None:
        session = _require_session(session)
        deletion_id, subject = envelope["data"]["deletion_id"], envelope["subject"]
        counts = await _recorded_counts(session, deletion_id)
        if counts is None:
            counts = await delete_account_data(session, subject)
            await session.execute(
                insert(runs).values(
                    deletion_id=deletion_id,
                    subject=subject,
                    status="deleted",
                    counts=dict(counts),
                )
            )

        async def confirm() -> None:
            await receipts.send_deletion_receipt(
                subject, component, deletion_id, DELETION_RESULT, counts
            )
            await session.execute(
                sa.update(runs)
                .where(runs.c.deletion_id == deletion_id)
                .values(status="receipt_sent")
            )

        after_commit(session, confirm)

    return handler


def on_export_requested(
    component: str,
    build_part: ExportBuilder,
    receipts: IdentityReceipts,
) -> Handler:
    """Handler `identity.account.export_requested`: część powstaje tylko dla składnika
    z `required_parts`; składnik bez danych zwraca archiwum z samym `manifest.json`."""

    async def handler(envelope: dict[str, Any], session: AsyncSession | None) -> None:
        session = _require_session(session)
        data = envelope["data"]
        if component not in data["required_parts"]:
            return
        archive = await build_part(session, envelope["subject"], data["export_id"])

        async def deliver() -> None:
            await receipts.send_export_part(
                data["export_id"], component, archive, repr_digest(archive)
            )

        after_commit(session, deliver)

    return handler

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
