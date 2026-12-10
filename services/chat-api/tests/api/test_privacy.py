# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/api/test_privacy.py
# Responsibility:   Implements test_privacy.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Blokady, ustawienia prywatności, zgłoszenia nadużyć z rozstrzygnięciami operatora i zdarzenia
lejka Premium na prawdziwym PostgreSQL i Valkey."""

import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest_asyncio

from nexus_chat.internal_app import create_internal_app
from nexus_chat.runtime import Runtime
from support.chat_api import (
    FIRST_USER,
    SECOND_USER,
    THIRD_USER,
    direct,
    group,
    headers_for,
    outbox,
)
from support.tokens import bearer

API = "/api/chat/v1"
OPERATOR_PANEL = {
    **bearer(scope="nexus.chat.internal", client_id="nexus-platform-service"),
    "X-Nexus-Operator": "operator-1",
}


@pytest_asyncio.fixture
async def internal(runtime: Runtime) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_internal_app(runtime))
    async with httpx.AsyncClient(transport=transport, base_url="http://chat.internal") as client:
        yield client


async def _send(api: httpx.AsyncClient, sub: str, conversation_id: str, body: str) -> Any:
    response = await api.post(
        f"{API}/conversations/{conversation_id}/messages",
        headers=headers_for(sub),
        json={"client_msg_id": str(uuid.uuid4()), "body": body},
    )
    return response


async def test_block_lifecycle_and_effect_on_new_conversations(api: httpx.AsyncClient) -> None:
    added = await api.post(
        f"{API}/blocks", headers=headers_for(FIRST_USER), json={"user_id": SECOND_USER}
    )
    assert added.status_code == 201
    again = await api.post(
        f"{API}/blocks", headers=headers_for(FIRST_USER), json={"user_id": SECOND_USER}
    )
    assert again.status_code == 204
    listed = await api.get(f"{API}/blocks", headers=headers_for(FIRST_USER))
    assert [item["user_id"] for item in listed.json()["items"]] == [SECOND_USER]
    refused = await api.post(
        f"{API}/conversations",
        headers=headers_for(SECOND_USER),
        json={"kind": "direct", "member_ids": [FIRST_USER]},
    )
    assert refused.status_code == 409
    removed = await api.delete(f"{API}/blocks/{SECOND_USER}", headers=headers_for(FIRST_USER))
    assert removed.status_code == 204
    assert (await api.get(f"{API}/blocks", headers=headers_for(FIRST_USER))).json()["items"] == []
    await direct(api, SECOND_USER, FIRST_USER)


async def test_blocking_own_account_is_rejected(api: httpx.AsyncClient) -> None:
    response = await api.post(
        f"{API}/blocks", headers=headers_for(FIRST_USER), json={"user_id": FIRST_USER}
    )
    assert response.status_code == 422


async def test_settings_default_update_and_contacts_only(api: httpx.AsyncClient) -> None:
    defaults = await api.get(f"{API}/settings", headers=headers_for(SECOND_USER))
    assert defaults.json() == {
        "read_receipts": True,
        "presence_visible": True,
        "last_seen_visible": True,
        "who_can_message": "contacts_and_requests",
    }
    changed = {**defaults.json(), "read_receipts": False, "who_can_message": "contacts_only"}
    saved = await api.put(f"{API}/settings", headers=headers_for(SECOND_USER), json=changed)
    assert saved.status_code == 200
    assert (await api.get(f"{API}/settings", headers=headers_for(SECOND_USER))).json() == changed
    refused = await api.post(
        f"{API}/conversations",
        headers=headers_for(FIRST_USER),
        json={"kind": "direct", "member_ids": [SECOND_USER]},
    )
    assert refused.status_code == 409


async def _reported_group(api: httpx.AsyncClient) -> tuple[str, str]:
    conversation = await group(api, FIRST_USER, [SECOND_USER, THIRD_USER])
    sent = await _send(api, SECOND_USER, conversation["id"], "Kup tanio!")
    return conversation["id"], sent.json()["id"]


async def test_report_keeps_evidence_and_publishes_event_without_content(
    api: httpx.AsyncClient, runtime: Runtime
) -> None:
    conversation_id, message_id = await _reported_group(api)
    response = await api.post(
        f"{API}/reports",
        headers=headers_for(FIRST_USER),
        json={
            "conversation_id": conversation_id,
            "message_ids": [message_id],
            "reason": "spam",
            "comment": "Reklama",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["state"] == "open"
    published = [e for e in await outbox(runtime) if e["type"] == "chat.report.created"]
    assert published[0]["data"] == {"object_id": response.json()["id"], "reason": "spam"}


async def test_report_must_target_one_other_member(api: httpx.AsyncClient) -> None:
    conversation_id, message_id = await _reported_group(api)
    own = await _send(api, FIRST_USER, conversation_id, "Moja")
    mixed = await api.post(
        f"{API}/reports",
        headers=headers_for(THIRD_USER),
        json={
            "conversation_id": conversation_id,
            "message_ids": [message_id, own.json()["id"]],
            "reason": "other",
        },
    )
    assert mixed.status_code == 422
    foreign = await api.post(
        f"{API}/reports",
        headers=headers_for(FIRST_USER),
        json={"conversation_id": str(uuid.uuid4()), "message_ids": [], "reason": "spam"},
    )
    assert foreign.status_code == 404


async def _open_report(api: httpx.AsyncClient) -> tuple[str, str, str]:
    conversation_id, message_id = await _reported_group(api)
    created = await api.post(
        f"{API}/reports",
        headers=headers_for(FIRST_USER),
        json={"conversation_id": conversation_id, "message_ids": [message_id], "reason": "spam"},
    )
    return conversation_id, message_id, created.json()["id"]


async def test_operator_lists_and_reads_reports(
    api: httpx.AsyncClient, internal: httpx.AsyncClient
) -> None:
    _, message_id, report_id = await _open_report(api)
    listed = await internal.get(f"{API}/internal/reports?state=open", headers=OPERATOR_PANEL)
    assert listed.status_code == 200, listed.text
    assert [item["id"] for item in listed.json()["items"]] == [report_id]
    found = await internal.get(f"{API}/internal/reports/{report_id}", headers=OPERATOR_PANEL)
    evidence = found.json()["evidence"]
    assert evidence[0]["id"] == message_id
    assert evidence[0]["body"] == "Kup tanio!"
    assert found.json()["reported_user_id"] == SECOND_USER


async def test_internal_reports_require_operator_panel_client(
    internal: httpx.AsyncClient,
) -> None:
    other = bearer(scope="nexus.chat.internal", client_id="nexus-search-service")
    response = await internal.get(f"{API}/internal/reports", headers=other)
    assert response.status_code == 403


async def test_remove_content_resolution_tombstones_messages(
    api: httpx.AsyncClient, internal: httpx.AsyncClient
) -> None:
    conversation_id, message_id, report_id = await _open_report(api)
    resolved = await internal.post(
        f"{API}/internal/reports/{report_id}/resolution",
        headers=OPERATOR_PANEL,
        json={"decision": "remove_content", "reason": "Spam handlowy"},
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["state"] == "actioned"
    assert resolved.json()["resolved_by"] == "operator-1"
    history = await api.get(
        f"{API}/conversations/{conversation_id}/messages", headers=headers_for(FIRST_USER)
    )
    removed = next(item for item in history.json()["items"] if item["id"] == message_id)
    assert removed["deleted_at"] is not None
    repeated = await internal.post(
        f"{API}/internal/reports/{report_id}/resolution",
        headers=OPERATOR_PANEL,
        json={"decision": "dismiss", "reason": "Ponownie"},
    )
    assert repeated.status_code == 409


async def test_mute_resolution_stops_sending(
    api: httpx.AsyncClient, internal: httpx.AsyncClient
) -> None:
    conversation_id, _, report_id = await _open_report(api)
    resolved = await internal.post(
        f"{API}/internal/reports/{report_id}/resolution",
        headers=OPERATOR_PANEL,
        json={"decision": "mute", "reason": "Spam", "until": "2999-01-01T00:00:00Z"},
    )
    assert resolved.status_code == 200, resolved.text
    blocked = await _send(api, SECOND_USER, conversation_id, "Znowu")
    assert blocked.status_code == 409
    allowed = await _send(api, FIRST_USER, conversation_id, "Dzięki")
    assert allowed.status_code == 201


async def test_resolution_requires_operator_header(
    api: httpx.AsyncClient, internal: httpx.AsyncClient
) -> None:
    _, _, report_id = await _open_report(api)
    headers = {k: v for k, v in OPERATOR_PANEL.items() if k != "X-Nexus-Operator"}
    response = await internal.post(
        f"{API}/internal/reports/{report_id}/resolution",
        headers=headers,
        json={"decision": "dismiss", "reason": "Brak naruszenia"},
    )
    assert response.status_code == 422


async def test_premium_extension_events_publish_once_per_view(
    api: httpx.AsyncClient, runtime: Runtime
) -> None:
    body = {
        "extension_id": "chat.thread.summarize",
        "kind": "viewed",
        "surface": "web",
        "session_id": str(uuid.uuid4()),
    }
    for _ in range(2):
        response = await api.post(
            f"{API}/premium-extension-events", headers=headers_for(FIRST_USER), json=body
        )
        assert response.status_code == 202
    activated = await api.post(
        f"{API}/premium-extension-events",
        headers=headers_for(FIRST_USER),
        json={**body, "kind": "activated"},
    )
    assert activated.status_code == 202
    types = [e["type"] for e in await outbox(runtime) if "premium" in e["type"]]
    assert types == ["chat.premium_extension.viewed", "chat.premium_extension.activated"]


async def test_unknown_premium_extension_is_rejected(api: httpx.AsyncClient) -> None:
    response = await api.post(
        f"{API}/premium-extension-events",
        headers=headers_for(FIRST_USER),
        json={
            "extension_id": "chat.unknown",
            "kind": "viewed",
            "surface": "web",
            "session_id": str(uuid.uuid4()),
        },
    )
    assert response.status_code == 422


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
