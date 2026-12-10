# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/api/test_internal_search.py
# Responsibility:   Implements test_internal_search.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy wewnętrzne dla Nexus Search (`search-documents`, `search-acl-groups`) i centrum
powiadomień (`notification-previews`) na prawdziwym PostgreSQL i Valkey."""

import re
import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest_asyncio

from nexus_chat.internal_app import create_internal_app
from nexus_chat.runtime import Runtime
from support.chat_api import FIRST_USER, SECOND_USER, THIRD_USER, direct, group, headers_for
from support.tokens import bearer

API = "/api/chat/v1"
INDEXER = bearer(scope="nexus.chat.internal", client_id="nexus-search-service")
NOTIFIER = bearer(scope="nexus.chat.internal", client_id="nexus-home-service")
DEEP_LINK = re.compile(r"^/(?!/)[^\s\\]*$")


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
    assert response.status_code == 201, response.text
    return response.json()


async def test_search_document_belongs_to_the_author(
    api: httpx.AsyncClient, internal: httpx.AsyncClient
) -> None:
    conversation = await group(api, FIRST_USER, [SECOND_USER], title="Projekt")
    message = await _send(api, FIRST_USER, conversation["id"], "Spotkanie o dziesiątej")
    found = await internal.get(
        f"{API}/internal/search-documents/{message['id']}?user_id={FIRST_USER}", headers=INDEXER
    )
    assert found.status_code == 200, found.text
    document = found.json()
    assert document["source"] == "chat"
    assert document["kind"] == "message"
    assert document["title"] == "Projekt"
    assert document["body_text"] == "Spotkanie o dziesiątej"
    assert document["acl"]["groups"] == [f"chat:conversation:{conversation['id']}"]
    assert DEEP_LINK.match(document["deep_link"])
    assert document["updated_at"].endswith("Z")
    other = await internal.get(
        f"{API}/internal/search-documents/{message['id']}?user_id={SECOND_USER}", headers=INDEXER
    )
    assert other.status_code == 404


async def test_deleted_message_has_no_document(
    api: httpx.AsyncClient, internal: httpx.AsyncClient
) -> None:
    conversation = await direct(api, FIRST_USER, SECOND_USER)
    message = await _send(api, FIRST_USER, conversation["id"], "Do usunięcia")
    await api.delete(f"{API}/messages/{message['id']}?scope=all", headers=headers_for(FIRST_USER))
    found = await internal.get(
        f"{API}/internal/search-documents/{message['id']}?user_id={FIRST_USER}", headers=INDEXER
    )
    assert found.status_code == 404


async def test_reindex_pages_through_authored_messages(
    api: httpx.AsyncClient, internal: httpx.AsyncClient
) -> None:
    conversation = await direct(api, FIRST_USER, SECOND_USER)
    sent = [await _send(api, FIRST_USER, conversation["id"], f"Wiadomość {n}") for n in range(3)]
    seen: list[str] = []
    cursor: str | None = None
    while True:
        query = f"user_id={FIRST_USER}&limit=2" + (f"&cursor={cursor}" if cursor else "")
        page = (
            await internal.get(f"{API}/internal/search-documents?{query}", headers=INDEXER)
        ).json()
        seen.extend(item["source_id"] for item in page["items"])
        cursor = page["next_cursor"]
        if cursor is None:
            break
    assert seen == [message["id"] for message in sent]


async def test_acl_groups_for_account_and_for_reconciliation(
    api: httpx.AsyncClient, internal: httpx.AsyncClient
) -> None:
    conversation = await group(api, FIRST_USER, [SECOND_USER, THIRD_USER])
    own = await internal.get(
        f"{API}/internal/search-acl-groups?user_id={THIRD_USER}", headers=INDEXER
    )
    assert own.json()["groups"] == [f"chat:conversation:{conversation['id']}"]
    pairs: list[dict[str, str]] = []
    cursor: str | None = None
    while True:
        query = "limit=2" + (f"&cursor={cursor}" if cursor else "")
        page = (
            await internal.get(f"{API}/internal/search-acl-groups?{query}", headers=INDEXER)
        ).json()
        pairs.extend(page["items"])
        cursor = page["next_cursor"]
        if cursor is None:
            break
    assert sorted(pair["member_user_id"] for pair in pairs) == sorted(
        [FIRST_USER, SECOND_USER, THIRD_USER]
    )


async def test_search_routes_reject_other_clients(internal: httpx.AsyncClient) -> None:
    response = await internal.get(
        f"{API}/internal/search-acl-groups?user_id={FIRST_USER}", headers=NOTIFIER
    )
    assert response.status_code == 403


async def test_notification_preview_shortens_body_and_hides_from_strangers(
    api: httpx.AsyncClient, internal: httpx.AsyncClient
) -> None:
    conversation = await group(api, FIRST_USER, [SECOND_USER], title="Zespół")
    message = await _send(api, FIRST_USER, conversation["id"], "x" * 300)
    found = await internal.get(
        f"{API}/internal/notification-previews/{message['id']}?user_id={SECOND_USER}"
        "&kind=chat.message.created",
        headers=NOTIFIER,
    )
    assert found.status_code == 200, found.text
    assert found.headers["cache-control"] == "no-store"
    preview = found.json()
    assert preview["title"] == "Zespół"
    assert len(preview["body"]) == 120
    assert preview["recipient_active"] is False
    stranger = await internal.get(
        f"{API}/internal/notification-previews/{message['id']}?user_id={THIRD_USER}",
        headers=NOTIFIER,
    )
    assert stranger.status_code == 404


async def test_notification_preview_of_conversation_request(
    api: httpx.AsyncClient, internal: httpx.AsyncClient
) -> None:
    conversation = await direct(api, FIRST_USER, SECOND_USER)
    found = await internal.get(
        f"{API}/internal/notification-previews/{conversation['id']}?user_id={SECOND_USER}"
        "&kind=chat.request.created",
        headers=NOTIFIER,
    )
    assert found.status_code == 200, found.text
    assert found.json()["title"] == "Prośba o rozmowę"
    sender = await internal.get(
        f"{API}/internal/notification-previews/{conversation['id']}?user_id={FIRST_USER}"
        "&kind=chat.request.created",
        headers=NOTIFIER,
    )
    assert sender.status_code == 404


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
