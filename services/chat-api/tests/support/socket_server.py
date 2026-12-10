# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/support/socket_server.py
# Responsibility:   Implements socket_server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Prawdziwy serwer uvicorn z brokerem WebSocket w pętli testu i klient ramek protokołu."""

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed

from nexus_chat.app import create_api_app
from nexus_chat.broker import protocol
from nexus_chat.runtime import Runtime
from nexus_chat.server import listener

#: Odbiór ramki w teście czeka najwyżej tyle sekund.
RECEIVE_SECONDS = 5.0


@asynccontextmanager
async def socket_server(runtime: Runtime) -> AsyncIterator[str]:
    """Funkcja uruchamia serwer API na wolnym porcie i zwraca adres brokera WebSocket."""
    server = listener(create_api_app(runtime), 0)
    task = asyncio.create_task(server.serve())
    while not server.started:
        await asyncio.sleep(0.01)
    port = server.servers[0].sockets[0].getsockname()[1]
    try:
        yield f"ws://127.0.0.1:{port}/api/chat/v1/ws"
    finally:
        await runtime.broker.shutdown(protocol.CLOSE_RESTART, "koniec testu")
        server.should_exit = True
        await task


def frame(frame_type: str, data: dict[str, Any], frame_id: str | None = None) -> str:
    envelope: dict[str, Any] = {"v": 1, "type": frame_type, "data": data}
    if frame_id is not None:
        envelope["id"] = frame_id
    return json.dumps(envelope)


async def receive(socket: ClientConnection, frame_type: str | None = None) -> dict[str, Any]:
    """Funkcja zwraca następną ramkę serwera; z `frame_type` pomija ramki innych typów."""
    while True:
        raw = await asyncio.wait_for(socket.recv(), RECEIVE_SECONDS)
        found: dict[str, Any] = json.loads(raw)
        if frame_type is None or found["type"] == frame_type:
            return found


async def event(socket: ClientConnection, kind: str) -> dict[str, Any]:
    """Funkcja zwraca dane następnej ramki `event` rodzaju `kind`."""
    while True:
        found = await receive(socket, "event")
        if found["data"]["kind"] == kind:
            data: dict[str, Any] = found["data"]
            return data


async def close_code(socket: ClientConnection) -> int | None:
    """Funkcja czeka na zamknięcie połączenia przez serwer i zwraca kod zamknięcia."""
    try:
        while True:
            await asyncio.wait_for(socket.recv(), RECEIVE_SECONDS)
    except ConnectionClosed as closed:
        return closed.rcvd.code if closed.rcvd else None


@asynccontextmanager
async def session(
    url: str,
    headers: dict[str, str] | None = None,
    hello: dict[str, Any] | None = None,
) -> AsyncIterator[tuple[ClientConnection, dict[str, Any]]]:
    """Funkcja otwiera połączenie, wysyła `hello` i zwraca gniazdo z ramką `ready`."""
    async with connect(url, additional_headers=headers or {}) as socket:
        data = {"client": {"name": "test", "version": "1"}, **(hello or {})}
        await socket.send(frame("hello", data, "h1"))
        ready = await receive(socket)
        assert ready["type"] == "ready", ready
        yield socket, ready


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
