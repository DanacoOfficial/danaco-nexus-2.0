# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_search_documents.py
# Responsibility:   Tests the SearchDocument routes for the search indexer.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Dokumenty dla indeksu Search na prawdziwym PostgreSQL, Valkey i lokalnym Nextcloud."""

from urllib.parse import urlsplit

from fastapi.testclient import TestClient

from support.fake_nextcloud import FakeNextcloud
from support.tokens import bearer

ACCOUNT = "3e4f5a6b-7c8d-4e9f-8a0b-1c2d3e4f5a6b"
BASE = "/api/cloud/v1/internal/search-documents"
SEARCH = bearer(
    scope="nexus.cloud.internal", sub="nexus-search-service", client_id="nexus-search-service"
)
WALLET = bearer(
    scope="nexus.cloud.internal", sub="nexus-wallet-service", client_id="nexus-wallet-service"
)


def store(client: TestClient, target: str, content: bytes) -> int:
    reply = client.post(
        f"/api/cloud/v1/internal/users/{ACCOUNT}/files",
        content=content,
        headers={**WALLET, "X-Target-Path": target},
    )
    assert reply.status_code == 201, reply.text
    return int(reply.json()["file_id"])


def test_documents_and_signed_content(
    internal_client: TestClient, nextcloud: FakeNextcloud
) -> None:
    text_id = store(internal_client, "/notatki/plan.txt", b"plan podrozy")
    image_id = store(internal_client, "/zdjecie.jpg", b"\xff\xd8obraz")
    single = internal_client.get(f"{BASE}/{text_id}", params={"user_id": ACCOUNT}, headers=SEARCH)
    assert single.status_code == 200, single.text
    document = single.json()
    assert document["source"] == "cloud"
    assert document["source_id"] == str(text_id)
    assert document["kind"] == "file"
    assert document["deep_link"] == f"/cloud/files/{text_id}"
    assert document["facets"]["path"] == "/Wallet/notatki/plan.txt"
    assert document["acl"] == {"users": [], "orgs": [], "groups": []}
    url = urlsplit(document["content_url"])
    content = internal_client.get(f"{url.path}?{url.query}")
    assert content.status_code == 200
    assert content.content == b"plan podrozy"
    replay = internal_client.get(f"{url.path}?{url.query}")
    assert replay.status_code == 403
    image = internal_client.get(f"{BASE}/{image_id}", params={"user_id": ACCOUNT}, headers=SEARCH)
    assert image.json()["content_url"] is None
    fresh = internal_client.get(f"{BASE}/{text_id}", params={"user_id": ACCOUNT}, headers=SEARCH)
    again = urlsplit(fresh.json()["content_url"])
    tampered = internal_client.get(f"{again.path}?{again.query.replace('sig=', 'sig=0')}")
    assert tampered.status_code == 403
    node = next(
        node for node in nextcloud.accounts[ACCOUNT].tree.values() if node.file_id == text_id
    )
    node.etag = "zmieniony"
    changed = internal_client.get(f"{again.path}?{again.query}")
    assert changed.status_code == 409


def test_document_list_pages_by_file_id(internal_client: TestClient) -> None:
    store(internal_client, "/a/1.txt", b"1")
    store(internal_client, "/b/2.txt", b"2")
    first = internal_client.get(
        BASE, params={"user_id": ACCOUNT, "limit": 2}, headers=SEARCH
    ).json()
    ids = [int(item["source_id"]) for item in first["items"]]
    assert ids == sorted(ids)
    assert first["next_cursor"] is not None
    rest = internal_client.get(
        BASE, params={"user_id": ACCOUNT, "cursor": first["next_cursor"]}, headers=SEARCH
    ).json()
    every = ids + [int(item["source_id"]) for item in rest["items"]]
    assert len(every) == len(set(every))
    assert rest["next_cursor"] is None
    branch = internal_client.get(
        BASE, params={"user_id": ACCOUNT, "path_prefix": "/Wallet/b"}, headers=SEARCH
    ).json()
    assert [item["facets"]["path"] for item in branch["items"]] == ["/Wallet/b/2.txt"]


def test_access_rules(internal_client: TestClient) -> None:
    unknown = "9f8e7d6c-5b4a-4392-8180-7f6e5d4c3b2a"
    assert (
        internal_client.get(f"{BASE}/1", params={"user_id": unknown}, headers=SEARCH).status_code
        == 404
    )
    assert internal_client.get(BASE, params={"user_id": ACCOUNT}, headers=WALLET).status_code == 403


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
