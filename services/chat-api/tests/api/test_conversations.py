# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/api/test_conversations.py
# Responsibility:   Implements test_conversations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rozmowy bezpośrednie i grupowe, prośby o rozmowę, członkostwo i zdarzenia `chat.*` na
prawdziwej bazie."""

import httpx
from sqlalchemy import text

from nexus_chat.runtime import Runtime
from support.chat_api import (
    FIRST_USER,
    READ_ONLY,
    SECOND_USER,
    THIRD_USER,
    direct,
    headers_for,
    outbox,
)


async def test_routes_require_token_and_scope(api: httpx.AsyncClient) -> None:
    assert (await api.get("/api/chat/v1/conversations")).status_code == 401
    response = await api.post(
        "/api/chat/v1/conversations",
        headers=headers_for(FIRST_USER, READ_ONLY),
        json={"kind": "direct", "member_ids": [SECOND_USER]},
    )
    assert response.status_code == 403


async def test_direct_conversation_is_a_request_until_accepted(
    api: httpx.AsyncClient, runtime: Runtime
) -> None:
    created = await direct(api, FIRST_USER, SECOND_USER)
    assert created["kind"] == "direct"
    assert sorted(created["member_ids"]) == sorted([FIRST_USER, SECOND_USER])
    again = await api.post(
        "/api/chat/v1/conversations",
        headers=headers_for(FIRST_USER),
        json={"kind": "direct", "member_ids": [SECOND_USER]},
    )
    assert again.status_code == 200
    assert again.json()["id"] == created["id"]

    seen = (await api.get("/api/chat/v1/conversations", headers=headers_for(SECOND_USER))).json()[
        "items"
    ]
    assert [(item["id"], item["state"]) for item in seen] == [(created["id"], "request")]
    send = await api.post(
        f"/api/chat/v1/conversations/{created['id']}/messages",
        headers=headers_for(SECOND_USER),
        json={"client_msg_id": "0193a1b2-1111-7000-8000-000000000001", "body": "Cześć"},
    )
    assert send.status_code == 404
    accepted = await api.post(
        f"/api/chat/v1/conversations/{created['id']}/request/accept",
        headers=headers_for(SECOND_USER),
    )
    assert accepted.status_code == 204
    detail = (
        await api.get(
            f"/api/chat/v1/conversations/{created['id']}", headers=headers_for(SECOND_USER)
        )
    ).json()
    assert detail["state"] == "active"

    types = [event["type"] for event in await outbox(runtime)]
    assert types == ["chat.conversation.created", "chat.request.created"]


async def test_direct_conversation_with_self_or_blocked_account_is_rejected(
    api: httpx.AsyncClient, runtime: Runtime
) -> None:
    self_chat = await api.post(
        "/api/chat/v1/conversations",
        headers=headers_for(FIRST_USER),
        json={"kind": "direct", "member_ids": [FIRST_USER]},
    )
    assert self_chat.status_code == 422
    async with runtime.sessions() as session, session.begin():
        await session.execute(
            text("INSERT INTO app.chat_blocks (blocker_id, blocked_id) VALUES (:a, :b)"),
            {"a": SECOND_USER, "b": FIRST_USER},
        )
    blocked = await api.post(
        "/api/chat/v1/conversations",
        headers=headers_for(FIRST_USER),
        json={"kind": "direct", "member_ids": [SECOND_USER]},
    )
    assert blocked.status_code == 409


async def test_group_membership_roles_and_limits(api: httpx.AsyncClient, runtime: Runtime) -> None:
    created = await api.post(
        "/api/chat/v1/conversations",
        headers=headers_for(FIRST_USER),
        json={"kind": "group", "title": "Projekt", "member_ids": [SECOND_USER]},
    )
    assert created.status_code == 201, created.text
    group = created.json()
    assert (group["role"], group["title"]) == ("owner", "Projekt")
    base = f"/api/chat/v1/conversations/{group['id']}"

    denied = await api.post(
        f"{base}/members", headers=headers_for(SECOND_USER), json={"member_ids": [THIRD_USER]}
    )
    assert denied.status_code == 409
    added = await api.post(
        f"{base}/members",
        headers=headers_for(FIRST_USER),
        json={"member_ids": [THIRD_USER, SECOND_USER]},
    )
    assert added.json() == {"added": [THIRD_USER]}
    members = (await api.get(f"{base}/members", headers=headers_for(THIRD_USER))).json()
    assert {(m["user_id"], m["role"]) for m in members} == {
        (FIRST_USER, "owner"),
        (SECOND_USER, "member"),
        (THIRD_USER, "member"),
    }

    renamed = await api.patch(base, headers=headers_for(FIRST_USER), json={"title": "Projekt 2027"})
    assert renamed.json()["title"] == "Projekt 2027"
    assert (
        await api.patch(base, headers=headers_for(THIRD_USER), json={"title": "X"})
    ).status_code == 409

    promoted = await api.patch(
        f"{base}/members/{SECOND_USER}", headers=headers_for(FIRST_USER), json={"role": "admin"}
    )
    assert promoted.status_code == 204
    removed = await api.delete(f"{base}/members/{THIRD_USER}", headers=headers_for(SECOND_USER))
    assert removed.status_code == 204
    assert (await api.get(base, headers=headers_for(THIRD_USER))).status_code == 404

    left = await api.delete(f"{base}/members/{FIRST_USER}", headers=headers_for(FIRST_USER))
    assert left.status_code == 204
    assert (await api.get(base, headers=headers_for(SECOND_USER))).json()["role"] == "owner"

    too_many = [f"0193a1b2-0000-7000-8000-{index:012d}" for index in range(1, 51)]
    limit = await api.post(
        "/api/chat/v1/conversations",
        headers=headers_for(FIRST_USER),
        json={"kind": "group", "title": "Duża", "member_ids": too_many},
    )
    assert limit.status_code == 429
    assert limit.json()["limit_name"] == "chat.group_members"

    types = [event["type"] for event in await outbox(runtime)]
    assert types.count("chat.member.added") == 2
    assert [
        e["data"]["reason"] for e in await outbox(runtime) if e["type"] == "chat.member.removed"
    ] == [
        "removed",
        "left",
    ]


async def test_membership_settings_and_hiding(api: httpx.AsyncClient) -> None:
    conversation = await direct(api, FIRST_USER, SECOND_USER)
    base = f"/api/chat/v1/conversations/{conversation['id']}"
    changed = await api.patch(
        f"{base}/membership",
        headers=headers_for(FIRST_USER),
        json={"notify_level": "mentions", "archived": True, "muted_until": "2030-01-01T00:00:00Z"},
    )
    assert changed.status_code == 200
    body = changed.json()
    assert (body["notify_level"], body["archived"]) == ("mentions", True)
    assert body["muted_until"].startswith("2030-01-01")
    assert (await api.delete(base, headers=headers_for(FIRST_USER))).status_code == 204
    listed = (await api.get("/api/chat/v1/conversations", headers=headers_for(FIRST_USER))).json()[
        "items"
    ]
    assert listed == []
    reopened = await direct(api, FIRST_USER, SECOND_USER)
    assert reopened["id"] == conversation["id"]
    listed = (await api.get("/api/chat/v1/conversations", headers=headers_for(FIRST_USER))).json()[
        "items"
    ]
    assert [item["id"] for item in listed] == [conversation["id"]]


async def test_conversation_list_is_paged_by_activity(api: httpx.AsyncClient) -> None:
    first = await direct(api, FIRST_USER, SECOND_USER)
    second = await direct(api, FIRST_USER, THIRD_USER)
    page = (
        await api.get("/api/chat/v1/conversations?limit=1", headers=headers_for(FIRST_USER))
    ).json()
    assert [item["id"] for item in page["items"]] == [second["id"]]
    following = (
        await api.get(
            f"/api/chat/v1/conversations?limit=1&cursor={page['next_cursor']}",
            headers=headers_for(FIRST_USER),
        )
    ).json()
    assert [item["id"] for item in following["items"]] == [first["id"]]
    assert following["next_cursor"] is None
    broken = await api.get("/api/chat/v1/conversations?cursor=%%%", headers=headers_for(FIRST_USER))
    assert broken.status_code == 400


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
