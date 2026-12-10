# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_versions.py
# Responsibility:   Tests the file version routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wersje plików na prawdziwym PostgreSQL, Valkey, clamd i lokalnym Nextcloud."""

from fastapi.testclient import TestClient

from support.fake_nextcloud import FakeNextcloud
from support.tokens import bearer

BASE = "/api/cloud/v1"
OWNER = "0b6c2d1e-7f8a-4b9c-8d0e-1f2a3b4c5d6e"
OTHER = "5a4b3c2d-1e0f-4a9b-8c7d-6e5f4a3b2c1d"


def writer(sub: str = OWNER) -> dict[str, str]:
    return bearer(scope="nexus.cloud.read nexus.cloud.write", sub=sub)


def put(client: TestClient, path: str, content: bytes, status: int = 201) -> None:
    reply = client.put(
        f"{BASE}/files/content", params={"path": path}, content=content, headers=writer()
    )
    assert reply.status_code == status, reply.text


def test_versions_list_download_and_restore(api_client: TestClient) -> None:
    put(api_client, "/doc.txt", b"first")
    put(api_client, "/doc.txt", b"second!", status=200)
    put(api_client, "/doc.txt", b"third", status=200)
    listed = api_client.get(f"{BASE}/files/versions", params={"path": "/doc.txt"}, headers=writer())
    assert listed.status_code == 200, listed.text
    versions = listed.json()
    assert [version["size_bytes"] for version in versions] == [7, 5]
    oldest = versions[-1]["version_id"]
    content = api_client.get(
        f"{BASE}/files/content",
        params={"path": "/doc.txt", "version": oldest},
        headers=writer(),
    )
    assert content.status_code == 200
    assert content.content == b"first"
    restored = api_client.post(
        f"{BASE}/files/versions/{oldest}/restore", json={"path": "/doc.txt"}, headers=writer()
    )
    assert restored.status_code == 200, restored.text
    assert restored.json()["size_bytes"] == 5
    current = api_client.get(f"{BASE}/files/content", params={"path": "/doc.txt"}, headers=writer())
    assert current.content == b"first"
    sizes = api_client.get(
        f"{BASE}/files/versions", params={"path": "/doc.txt"}, headers=writer()
    ).json()
    assert sorted(version["size_bytes"] for version in sizes) == [5, 7]


def test_unknown_versions_are_not_found(api_client: TestClient) -> None:
    put(api_client, "/doc.txt", b"first")
    missing = api_client.post(
        f"{BASE}/files/versions/123/restore", json={"path": "/doc.txt"}, headers=writer()
    )
    assert missing.status_code == 404
    malformed = api_client.post(
        f"{BASE}/files/versions/abc/restore", json={"path": "/doc.txt"}, headers=writer()
    )
    assert malformed.status_code == 404
    download = api_client.get(
        f"{BASE}/files/content", params={"path": "/doc.txt", "version": "x1"}, headers=writer()
    )
    assert download.status_code == 404


def test_folder_has_no_versions(api_client: TestClient) -> None:
    api_client.post(f"{BASE}/folders", json={"path": "/docs"}, headers=writer())
    reply = api_client.get(f"{BASE}/files/versions", params={"path": "/docs"}, headers=writer())
    assert reply.status_code == 400


def test_restore_checks_space(api_client: TestClient, nextcloud: FakeNextcloud) -> None:
    put(api_client, "/doc.txt", b"0123456789")
    put(api_client, "/doc.txt", b"x", status=200)
    version = api_client.get(
        f"{BASE}/files/versions", params={"path": "/doc.txt"}, headers=writer()
    ).json()[0]["version_id"]
    nextcloud.accounts[OWNER].quota = 4
    reply = api_client.post(
        f"{BASE}/files/versions/{version}/restore", json={"path": "/doc.txt"}, headers=writer()
    )
    assert reply.status_code == 429


def test_versions_of_other_accounts_are_hidden(api_client: TestClient) -> None:
    put(api_client, "/doc.txt", b"first")
    reply = api_client.get(
        f"{BASE}/files/versions", params={"path": "/doc.txt"}, headers=writer(OTHER)
    )
    assert reply.status_code == 404


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
