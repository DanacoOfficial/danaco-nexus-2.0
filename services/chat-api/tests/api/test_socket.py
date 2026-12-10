# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/api/test_socket.py
# Responsibility:   Implements test_socket.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Broker WebSocket na prawdziwym serwerze uvicorn, PostgreSQL i Valkey: powitanie, wysyłka
z potwierdzeniem, rozsyłanie, wznowienie, ramki ulotne i kody zamknięcia."""

import uuid
from collections.abc import AsyncIterator

import httpx
import pytest
import pytest_asyncio
from websockets.asyncio.client import connect

from nexus_chat.broker import connection, protocol
from nexus_chat.runtime import Runtime
from support.chat_api import FIRST_USER, READ_ONLY, SECOND_USER, direct, group, headers_for
from support.socket_server import (
    close_code,
    event,
    frame,
    receive,
    session,
    socket_server,
)
from support.tokens import access_token


@pytest_asyncio.fixture
async def url(runtime: Runtime) -> AsyncIterator[str]:
    async with socket_server(runtime) as address:
        yield address


def _send(conversation_id: str, body: str, client_msg_id: str | None = None) -> str:
    data = {
        "conversation_id": conversation_id,
        "client_msg_id": client_msg_id or str(uuid.uuid4()),
        "body": body,
    }
    return frame("send", data, "s1")


async def test_send_acknowledges_and_reaches_both_members(api: httpx.AsyncClient, url: str) -> None:
    conversation = await direct(api, FIRST_USER, SECOND_USER)
    async with (
        session(url, headers_for(FIRST_USER)) as (sender, ready),
        session(url, headers_for(SECOND_USER)) as (recipient, _),
    ):
        assert ready["id"] == "h1"
        assert ready["data"]["heartbeat_s"] == protocol.HEARTBEAT_SECONDS
        assert ready["data"]["session_resumed"] is False
        await sender.send(_send(conversation["id"], "Cześć"))
        ack = await receive(sender, "ack")
        assert ack["id"] == "s1"
        assert ack["data"]["seq"] == 1
        delivered = await event(recipient, "message.sent")
        assert delivered["conversation_id"] == conversation["id"]
        assert delivered["payload"]["body"] == "Cześć"
        assert delivered["payload"]["id"] == ack["data"]["message_id"]
        assert delivered["stream_id"]
        own = await event(sender, "message.sent")
        assert own["seq"] == 1


async def test_repeated_send_returns_the_same_ack(api: httpx.AsyncClient, url: str) -> None:
    conversation = await direct(api, FIRST_USER, SECOND_USER)
    client_msg_id = str(uuid.uuid4())
    async with session(url, headers_for(FIRST_USER)) as (socket, _):
        await socket.send(_send(conversation["id"], "Raz", client_msg_id))
        first = await receive(socket, "ack")
        await socket.send(_send(conversation["id"], "Raz", client_msg_id))
        second = await receive(socket, "ack")
    assert first["data"] == second["data"]


async def test_token_in_hello_frame_authenticates_native_client(url: str) -> None:
    hello = {"token": access_token(sub=FIRST_USER)}
    async with session(url, hello=hello) as (_, ready):
        assert ready["data"]["connection_id"]


@pytest.mark.parametrize(
    "hello",
    [
        {"client": {"name": "test", "version": "1"}},
        {"client": {"name": "test", "version": "1"}, "token": "nie-token"},
    ],
)
async def test_missing_or_invalid_token_closes_with_4401(
    url: str, hello: dict[str, object]
) -> None:
    async with connect(url) as socket:
        await socket.send(frame("hello", hello))
        assert await close_code(socket) == protocol.CLOSE_UNAUTHORIZED


async def test_first_frame_other_than_hello_closes_with_4401(url: str) -> None:
    async with connect(url, additional_headers=headers_for(FIRST_USER)) as socket:
        await socket.send(frame("ping", {}))
        assert await close_code(socket) == protocol.CLOSE_UNAUTHORIZED


async def test_oversized_frame_closes_with_4413(url: str) -> None:
    async with session(url, headers_for(FIRST_USER)) as (socket, _):
        await socket.send("x" * (protocol.MAX_CLIENT_FRAME_BYTES + 1))
        assert await close_code(socket) == protocol.CLOSE_FRAME_TOO_LARGE


async def test_invalid_frame_reports_error_and_keeps_connection(url: str) -> None:
    async with session(url, headers_for(FIRST_USER)) as (socket, _):
        await socket.send("{nie json")
        error = await receive(socket, "error")
        assert error["data"]["code"] == "invalid-frame"
        await socket.send(frame("send", {"conversation_id": str(uuid.uuid4())}, "bad"))
        error = await receive(socket, "error")
        assert error["id"] == "bad"
        await socket.send(frame("ping", {}, "p1"))
        pong = await receive(socket, "pong")
        assert pong["id"] == "p1"


async def test_send_to_foreign_conversation_reports_not_found(url: str) -> None:
    async with session(url, headers_for(FIRST_USER)) as (socket, _):
        await socket.send(_send(str(uuid.uuid4()), "Halo"))
        error = await receive(socket, "error")
        assert error["data"]["code"] == "not-found"


async def test_read_only_token_cannot_send(api: httpx.AsyncClient, url: str) -> None:
    conversation = await direct(api, FIRST_USER, SECOND_USER)
    async with session(url, headers_for(FIRST_USER, READ_ONLY)) as (socket, _):
        await socket.send(_send(conversation["id"], "Halo"))
        error = await receive(socket, "error")
        assert error["data"]["code"] == "forbidden"


async def test_resume_delivers_events_missed_while_offline(
    api: httpx.AsyncClient, url: str
) -> None:
    conversation = await direct(api, FIRST_USER, SECOND_USER)
    path = f"/api/chat/v1/conversations/{conversation['id']}/messages"
    async with session(url, headers_for(SECOND_USER)) as (socket, _):
        await api.post(
            path,
            headers=headers_for(FIRST_USER),
            json={"client_msg_id": str(uuid.uuid4()), "body": "1"},
        )
        first = await event(socket, "message.sent")
    await api.post(
        path,
        headers=headers_for(FIRST_USER),
        json={"client_msg_id": str(uuid.uuid4()), "body": "2"},
    )
    hello = {"resume_from": first["stream_id"]}
    async with session(url, headers_for(SECOND_USER), hello) as (socket, ready):
        assert ready["data"]["session_resumed"] is True
        missed = await event(socket, "message.sent")
        assert missed["payload"]["body"] == "2"


async def test_unknown_resume_point_requires_resync(url: str) -> None:
    hello = {"resume_from": "99999999999999-0"}
    async with session(url, headers_for(FIRST_USER), hello) as (socket, ready):
        assert ready["data"]["session_resumed"] is False
        resync = await receive(socket, "resync_required")
        assert resync["data"]["reason"] == "stream_lost"


async def test_rest_edit_and_delete_reach_open_connections(
    api: httpx.AsyncClient, url: str
) -> None:
    conversation = await direct(api, FIRST_USER, SECOND_USER)
    sent = await api.post(
        f"/api/chat/v1/conversations/{conversation['id']}/messages",
        headers=headers_for(FIRST_USER),
        json={"client_msg_id": str(uuid.uuid4()), "body": "Przed"},
    )
    message_id = sent.json()["id"]
    async with session(url, headers_for(SECOND_USER)) as (socket, _):
        await api.patch(
            f"/api/chat/v1/messages/{message_id}",
            headers=headers_for(FIRST_USER),
            json={"body": "Po"},
        )
        edited = await event(socket, "message.edited")
        assert edited["payload"]["body"] == "Po"
        await api.delete(
            f"/api/chat/v1/messages/{message_id}?scope=all", headers=headers_for(FIRST_USER)
        )
        deleted = await event(socket, "message.deleted")
        assert deleted["payload"] == {"message_id": message_id, "scope": "all"}


async def test_typing_and_read_receipt_reach_the_other_member(
    api: httpx.AsyncClient, url: str
) -> None:
    conversation = await group(api, FIRST_USER, [SECOND_USER])
    async with (
        session(url, headers_for(FIRST_USER)) as (first, _),
        session(url, headers_for(SECOND_USER)) as (second, _),
    ):
        typing = {"conversation_id": conversation["id"], "state": "started"}
        await first.send(frame("typing", typing))
        received = await receive(second, "typing")
        assert received["data"] == {**typing, "user_id": FIRST_USER}
        await first.send(_send(conversation["id"], "Treść"))
        await receive(first, "ack")
        await second.send(frame("read", {"conversation_id": conversation["id"], "seq": 1}))
        receipt = await event(first, "receipt.updated")
        assert receipt["payload"] == {"user_id": SECOND_USER, "last_read_seq": 1}


async def test_presence_announces_online_and_offline(api: httpx.AsyncClient, url: str) -> None:
    await group(api, FIRST_USER, [SECOND_USER])
    async with session(url, headers_for(FIRST_USER)) as (watcher, _):
        async with session(url, headers_for(SECOND_USER)):
            online = await receive(watcher, "presence")
            assert online["data"]["user_id"] == SECOND_USER
            assert online["data"]["state"] == "online"
        offline = await receive(watcher, "presence")
        assert offline["data"]["state"] == "offline"


async def test_missing_ping_closes_with_4408(url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(protocol, "PING_TIMEOUT_SECONDS", 0.3)
    monkeypatch.setattr(connection, "WATCH_INTERVAL_SECONDS", 0.1)
    async with session(url, headers_for(FIRST_USER)) as (socket, _):
        assert await close_code(socket) == protocol.CLOSE_PING_TIMEOUT


async def test_frame_flood_closes_with_4429(url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(protocol, "FRAME_LIMIT", 3)
    async with session(url, headers_for(FIRST_USER)) as (socket, _):
        for _ in range(5):
            await socket.send(frame("ping", {}))
        assert await close_code(socket) == protocol.CLOSE_RATE_LIMITED


async def test_process_restart_closes_with_1012(runtime: Runtime, url: str) -> None:
    async with session(url, headers_for(FIRST_USER)) as (socket, _):
        assert len(runtime.broker) == 1
        await runtime.broker.shutdown(protocol.CLOSE_RESTART, "restart")
        assert await close_code(socket) == protocol.CLOSE_RESTART
    async with connect(url) as socket:
        assert await close_code(socket) == protocol.CLOSE_RESTART


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
