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

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class Privacy:
    """Klasa opisuje ustawienia prywatności; brak wiersza oznacza wartości domyślne."""

    read_receipts: bool = True
    presence_visible: bool = True
    last_seen_visible: bool = True


async def privacy(session: AsyncSession, sub: str) -> Privacy:
    row = (
        await session.execute(
            text(
                "SELECT read_receipts, presence_visible, last_seen_visible "
                "FROM app.chat_user_settings WHERE user_id = :s"
            ),
            {"s": sub},
        )
    ).first()
    if row is None:
        return Privacy()
    return Privacy(read_receipts=row[0], presence_visible=row[1], last_seen_visible=row[2])


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
