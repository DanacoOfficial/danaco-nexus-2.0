# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/routes/socket.py
# Responsibility:   Implements socket.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasa brokera WebSocket `/api/chat/v1/ws`."""

from fastapi import APIRouter, WebSocket

from nexus_chat.broker.connection import Connection

router = APIRouter()


@router.websocket("/ws")
async def broker_socket(websocket: WebSocket) -> None:
    """Trasa przyjmuje połączenie i przekazuje je obsłudze brokera; token przychodzi w nagłówku
    `Authorization` (BFF, klient natywny) albo w ramce `hello`, nigdy w adresie URL."""
    await Connection(websocket.app.state.runtime, websocket).run()


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
