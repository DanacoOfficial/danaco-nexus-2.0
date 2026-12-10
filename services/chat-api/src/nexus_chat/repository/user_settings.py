# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/repository/user_settings.py
# Responsibility:   Implements user_settings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapytania SQL ustawień prywatności konta w czacie (`app.chat_user_settings`)."""

from dataclasses import asdict, dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class Privacy:
    """Klasa opisuje ustawienia prywatności; brak wiersza oznacza wartości domyślne."""

    read_receipts: bool = True
    presence_visible: bool = True
    last_seen_visible: bool = True
    who_can_message: str = "contacts_and_requests"


async def privacy(session: AsyncSession, sub: str) -> Privacy:
    row = (
        await session.execute(
            text(
                "SELECT read_receipts, presence_visible, last_seen_visible, who_can_message "
                "FROM app.chat_user_settings WHERE user_id = :s"
            ),
            {"s": sub},
        )
    ).first()
    return Privacy() if row is None else Privacy(*row)


async def save(session: AsyncSession, sub: str, settings: Privacy) -> None:
    await session.execute(
        text(
            "INSERT INTO app.chat_user_settings (user_id, read_receipts, presence_visible, "
            "last_seen_visible, who_can_message) VALUES (:s, :read_receipts, :presence_visible, "
            ":last_seen_visible, :who_can_message) ON CONFLICT (user_id) DO UPDATE SET "
            "read_receipts = EXCLUDED.read_receipts, presence_visible = EXCLUDED.presence_visible, "
            "last_seen_visible = EXCLUDED.last_seen_visible, "
            "who_can_message = EXCLUDED.who_can_message"
        ),
        {"s": sub, **asdict(settings)},
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
