# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/broker/registry.py
# Responsibility:   Implements registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rejestr połączeń WebSocket procesu: liczba połączeń i zamknięcie wszystkich przy restarcie."""

import asyncio
from typing import Final, Protocol

#: Zamknięcie połączeń przy restarcie czeka na opróżnienie kolejek najwyżej tyle sekund.
DRAIN_SECONDS: Final = 5.0


class Closable(Protocol):
    async def close(self, code: int, reason: str) -> None: ...


class Broker:
    """Klasa przechowuje otwarte połączenia procesu."""

    def __init__(self) -> None:
        self._connections: set[Closable] = set()
        self.accepting = True

    def __len__(self) -> int:
        return len(self._connections)

    def add(self, connection: Closable) -> None:
        self._connections.add(connection)

    def discard(self, connection: Closable) -> None:
        self._connections.discard(connection)

    async def shutdown(self, code: int, reason: str) -> None:
        """Metoda przestaje przyjmować połączenia i zamyka otwarte kodem `code`."""
        self.accepting = False
        closing = [
            asyncio.ensure_future(connection.close(code, reason))
            for connection in list(self._connections)
        ]
        if closing:
            await asyncio.wait(closing, timeout=DRAIN_SECONDS)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
