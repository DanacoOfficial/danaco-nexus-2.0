# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/api/test_messages.py
# Responsibility:   Implements test_messages.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wiadomości: numeracja `seq`, idempotencja, historia, edycja, usuwanie, kursor odczytu i
zdarzenia bez treści."""

import uuid
from typing import Any

import httpx
from sqlalchemy import text

from nexus_chat.runtime import Runtime
from support.chat_api import FIRST_USER, SECOND_USER, THIRD_USER, direct, headers_for, outbox

OUTSIDER = "0193a1b2-0000-7000-8000-0000000000ff"


async def group(api: httpx.AsyncClient, members: list[str]) -> str:
    response = await api.post(
        "/api/chat/v1/conversations",
        headers=headers_for(FIRST_USER),
        json={"kind": "group", "title": "Zespół", "member_ids": members},
    )
    conversation_id: str = response.json()["id"]
    return conversation_id


async def send(
    api: httpx.AsyncClient, sender: str, conversation_id: str, body: str, **extra: Any
) -> httpx.Response:
    payload = {"client_msg_id": str(uuid.uuid4()), "body": body, **extra}
    return await api.post(
        f"/api/chat/v1/conversations/{conversation_id}/messages",
        headers=headers_for(sender),
        json=payload,
    )


async def test_messages_get_consecutive_numbers_and_retry_is_idempotent(
    api: httpx.AsyncClient, runtime: Runtime
) -> None:
    conversation_id = await group(api, [SECOND_USER])
    first = await send(
        api, FIRST_USER, conversation_id, "Dzień dobry", mentions=[SECOND_USER, THIRD_USER]
    )
    assert first.status_code == 201
    assert first.json()["seq"] == 1
    assert first.json()["mentions"] == [SECOND_USER]
    payload = {"client_msg_id": str(uuid.uuid4()), "body": "  Druga  "}
    url = f"/api/chat/v1/conversations/{conversation_id}/messages"
    second = await api.post(url, headers=headers_for(SECOND_USER), json=payload)
    retry = await api.post(url, headers=headers_for(SECOND_USER), json=payload)
    assert (second.status_code, retry.status_code) == (201, 200)
    assert retry.json()["id"] == second.json()["id"]
    assert (second.json()["seq"], second.json()["body"]) == (2, "Druga")

    created = [e for e in await outbox(runtime) if e["type"] == "chat.message.created"]
    assert len(created) == 2
    assert created[0]["data"]["recipient_ids"] == [SECOND_USER]
    assert created[0]["data"]["mention_ids"] == [SECOND_USER]
    assert "Dzień dobry" not in str(created)


async def test_history_pages_by_seq_and_new_members_see_only_later_messages(
    api: httpx.AsyncClient,
) -> None:
    conversation_id = await group(api, [SECOND_USER])
    for index in range(1, 6):
        response = await send(api, FIRST_USER, conversation_id, f"wiadomość {index}")
        assert response.status_code == 201
    base = f"/api/chat/v1/conversations/{conversation_id}/messages"
    reader = headers_for(SECOND_USER)
    latest = (await api.get(f"{base}?limit=2", headers=reader)).json()["items"]
    assert [m["seq"] for m in latest] == [4, 5]
    older = (await api.get(f"{base}?limit=2&before_seq=4", headers=reader)).json()["items"]
    assert [m["seq"] for m in older] == [2, 3]
    newer = (await api.get(f"{base}?after_seq=3", headers=reader)).json()["items"]
    assert [m["seq"] for m in newer] == [4, 5]

    await api.post(
        f"/api/chat/v1/conversations/{conversation_id}/members",
        headers=headers_for(FIRST_USER),
        json={"member_ids": [THIRD_USER]},
    )
    await send(api, FIRST_USER, conversation_id, "witaj w zespole")
    visible = (await api.get(base, headers=headers_for(THIRD_USER))).json()["items"]
    assert [m["seq"] for m in visible] == [6]
    assert (await api.get(base, headers=headers_for(OUTSIDER))).status_code == 404


async def test_edit_within_window_and_delete_for_me_or_all(
    api: httpx.AsyncClient, runtime: Runtime
) -> None:
    conversation_id = await group(api, [SECOND_USER])
    message = (await send(api, SECOND_USER, conversation_id, "pierwotna")).json()
    url = f"/api/chat/v1/messages/{message['id']}"
    edited = await api.patch(url, headers=headers_for(SECOND_USER), json={"body": "poprawiona"})
    assert edited.status_code == 200
    assert edited.json()["body"] == "poprawiona"
    assert edited.json()["edited_at"] is not None
    foreign = await api.patch(url, headers=headers_for(FIRST_USER), json={"body": "cudza"})
    assert foreign.status_code == 409

    async with runtime.sessions() as session, session.begin():
        await session.execute(
            text(
                "UPDATE app.chat_messages SET created_at = now() - interval '1 hour' WHERE id = :id"
            ),
            {"id": message["id"]},
        )
    late = await api.patch(url, headers=headers_for(SECOND_USER), json={"body": "za późno"})
    assert late.status_code == 409

    hidden = await api.delete(f"{url}?scope=me", headers=headers_for(FIRST_USER))
    assert hidden.status_code == 204
    base = f"/api/chat/v1/conversations/{conversation_id}/messages"
    assert (await api.get(base, headers=headers_for(FIRST_USER))).json()["items"] == []
    assert len((await api.get(base, headers=headers_for(SECOND_USER))).json()["items"]) == 1

    removed = await api.delete(f"{url}?scope=all", headers=headers_for(FIRST_USER))
    assert removed.status_code == 204
    tombstone = (await api.get(base, headers=headers_for(SECOND_USER))).json()["items"][0]
    assert tombstone["body"] == ""
    assert tombstone["deleted_at"] is not None
    types = [event["type"] for event in await outbox(runtime)]
    assert types.count("chat.message.edited") == 1
    assert types.count("chat.message.deleted") == 1


async def test_member_cannot_delete_foreign_message_for_everyone(api: httpx.AsyncClient) -> None:
    conversation_id = await group(api, [SECOND_USER, THIRD_USER])
    message = (await send(api, SECOND_USER, conversation_id, "moja")).json()
    response = await api.delete(
        f"/api/chat/v1/messages/{message['id']}?scope=all", headers=headers_for(THIRD_USER)
    )
    assert response.status_code == 409


async def test_read_cursor_moves_forward_and_unread_count_follows(
    api: httpx.AsyncClient, runtime: Runtime
) -> None:
    conversation_id = (await direct(api, FIRST_USER, SECOND_USER))["id"]
    reader = headers_for(SECOND_USER)
    await api.post(f"/api/chat/v1/conversations/{conversation_id}/request/accept", headers=reader)
    for index in range(3):
        await send(api, FIRST_USER, conversation_id, f"wiadomość {index}")
    listed = (await api.get("/api/chat/v1/conversations", headers=reader)).json()["items"]
    assert listed[0]["unread_count"] == 3
    url = f"/api/chat/v1/conversations/{conversation_id}/read"
    await runtime.valkey.set(f"chat:notified:{SECOND_USER}:{conversation_id}", "1")
    assert (await api.post(url, headers=reader, json={"seq": 2})).json() == {"last_read_seq": 2}
    assert (await api.post(url, headers=reader, json={"seq": 1})).json() == {"last_read_seq": 2}
    assert (await api.post(url, headers=reader, json={"seq": 99})).json() == {"last_read_seq": 3}
    listed = (await api.get("/api/chat/v1/conversations", headers=reader)).json()["items"]
    assert listed[0]["unread_count"] == 0
    reads = [e for e in await outbox(runtime) if e["type"] == "chat.conversation.read"]
    assert [event["data"]["seq"] for event in reads] == [2]


async def test_list_shows_preview_of_last_visible_message(api: httpx.AsyncClient) -> None:
    conversation_id = await group(api, [SECOND_USER])
    first = (await send(api, FIRST_USER, conversation_id, "Plan na jutro")).json()
    last = (await send(api, SECOND_USER, conversation_id, "x" * 300)).json()

    async def preview(user: str) -> dict[str, Any] | None:
        listed = (await api.get("/api/chat/v1/conversations", headers=headers_for(user))).json()
        item: dict[str, Any] | None = listed["items"][0]["last_message"]
        return item

    shown = await preview(FIRST_USER)
    assert shown == {
        "sender_id": SECOND_USER,
        "kind": "text",
        "preview": "x" * 140,
        "deleted": False,
    }
    await api.delete(
        f"/api/chat/v1/messages/{last['id']}?scope=me", headers=headers_for(FIRST_USER)
    )
    assert (await preview(FIRST_USER) or {})["preview"] == "Plan na jutro"
    assert (await preview(SECOND_USER) or {})["preview"] == "x" * 140
    await api.delete(
        f"/api/chat/v1/messages/{first['id']}?scope=all", headers=headers_for(FIRST_USER)
    )
    assert await preview(FIRST_USER) == {
        "sender_id": FIRST_USER,
        "kind": "text",
        "preview": "",
        "deleted": True,
    }


async def test_empty_or_too_long_message_is_rejected(api: httpx.AsyncClient) -> None:
    conversation_id = await group(api, [SECOND_USER])
    assert (await send(api, FIRST_USER, conversation_id, "   ")).status_code == 422
    assert (await send(api, FIRST_USER, conversation_id, "x" * 4001)).status_code == 422


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
