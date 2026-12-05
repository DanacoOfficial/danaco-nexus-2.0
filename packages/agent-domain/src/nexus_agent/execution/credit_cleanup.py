# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/execution/credit_cleanup.py
# Responsibility:   Implements credit_cleanup.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Sprzątanie stanu pracy rozmów zatrzymanych z braku kredytów."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from sqlalchemy import select, update

from nexus_agent.account_services import CreditAccounting
from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Run, utcnow
from nexus_agent.engine.cli_sessions import delete_session_write


async def release_sessions_without_credits(
    settings: Settings, database: Database, credits: CreditAccounting
) -> int:
    """Kasuje zapis sesji CLI rozmów zatrzymanych z braku kredytów, gdy konta nie doładowano.

    Zatrzymana rozmowa czeka ``session_after_credits_h`` godzin: doładowanie i nowa wiadomość
    wznawiają pracę z pełnym kontekstem. Potem znika zapis sesji CLI; rozmowa, wiadomości
    i pliki zostają. Zwraca liczbę rozmów, którym skasowano zapis.
    """
    cutoff = utcnow() - timedelta(hours=settings.session_after_credits_h)
    async with database.session() as session:
        stopped = (
            await session.execute(
                select(Run.id, Run.conversation_id, Run.finished_at).where(
                    Run.end_reason == "kredyty", Run.finished_at < cutoff
                )
            )
        ).all()
    deleted = 0
    for run_id, conversation_id, finished_at in stopped:
        outcome = "kredyty_doladowane"
        if await _session_abandoned(database, conversation_id, finished_at, credits, settings):
            outcome = "kredyty_sesja_usunieta"
            deleted += 1
        async with database.session() as session:
            await session.execute(update(Run).where(Run.id == run_id).values(end_reason=outcome))
    return deleted


async def _session_abandoned(
    database: Database,
    conversation_id: uuid.UUID,
    finished_at: datetime,
    credits: CreditAccounting,
    settings: Settings,
) -> bool:
    """Czy rozmowa nadal bez kredytów i bez dalszej pracy; wtedy kasuje zapis jej sesji CLI."""
    async with database.session() as session:
        conversation = await session.get(Conversation, conversation_id)
        continued = await session.scalar(
            select(Run.id)
            .where(Run.conversation_id == conversation_id, Run.created_at > finished_at)
            .limit(1)
        )
    if conversation is None or continued is not None:
        return False
    account = await credits.billing_account(conversation.owner_id)
    if await credits.balance(account) >= max(1, credits.min_order_balance):
        return False
    if conversation.claude_session_id:
        delete_session_write(settings.claude_profile_dir, conversation.claude_session_id)
    return True

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
