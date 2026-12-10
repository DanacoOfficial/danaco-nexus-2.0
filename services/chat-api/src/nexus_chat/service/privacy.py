# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/service/privacy.py
# Responsibility:   Implements privacy.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Reguły blokad i ustawień prywatności konta w czacie."""

from nexus_api_contracts.problems import ProblemError
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_chat.repository import moderation as store
from nexus_chat.repository import user_settings
from nexus_chat.repository.moderation import Block
from nexus_chat.repository.user_settings import Privacy
from nexus_chat.service.conversations import Actor

__all__ = ["Block", "Privacy", "block", "blocks", "save_settings", "settings", "unblock"]


async def blocks(session: AsyncSession, actor: Actor) -> list[Block]:
    return await store.blocks(session, actor.sub)


async def block(session: AsyncSession, actor: Actor, user_id: str) -> bool:
    """Funkcja blokuje konto `user_id` i zwraca `True`, gdy blokady wcześniej nie było."""
    if user_id == actor.sub:
        raise ProblemError(
            "validation-failed",
            "Nie można zablokować własnego konta.",
            errors=[{"pointer": "/user_id", "detail": "podaj inne konto"}],
        )
    return await store.add_block(session, actor.sub, user_id)


async def unblock(session: AsyncSession, actor: Actor, user_id: str) -> None:
    await store.remove_block(session, actor.sub, user_id)


async def settings(session: AsyncSession, actor: Actor) -> Privacy:
    return await user_settings.privacy(session, actor.sub)


async def save_settings(session: AsyncSession, actor: Actor, values: Privacy) -> None:
    await user_settings.save(session, actor.sub, values)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
