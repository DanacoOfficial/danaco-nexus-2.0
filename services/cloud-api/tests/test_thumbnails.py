# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_thumbnails.py
# Responsibility:   Tests the file thumbnail route of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Miniatury plików na lokalnym Nextcloud."""

from fastapi.testclient import TestClient

from support.fake_nextcloud import PREVIEW_PNG, FakeNextcloud
from support.tokens import bearer

BASE = "/api/cloud/v1"
ACCOUNT = "3c4d5e6f-7a8b-4c9d-8e0f-1a2b3c4d5e6f"


def writer() -> dict[str, str]:
    return bearer(scope="nexus.cloud.read nexus.cloud.write", sub=ACCOUNT)


def upload(client: TestClient, path: str, content: bytes) -> int:
    reply = client.put(
        f"{BASE}/files/content", params={"path": path}, content=content, headers=writer()
    )
    assert reply.status_code == 201, reply.text
    info = client.get(f"{BASE}/files/info", params={"path": path}, headers=writer())
    return int(info.json()["file_id"])


def test_image_thumbnail(api_client: TestClient, nextcloud: FakeNextcloud) -> None:
    file_id = upload(api_client, "/a.png", b"\x89PNG obraz")
    reply = api_client.get(
        f"{BASE}/files/thumbnail", params={"file_id": file_id, "size": 128}, headers=writer()
    )
    assert reply.status_code == 200, reply.text
    assert reply.content == PREVIEW_PNG
    assert reply.headers["content-type"] == "image/png"
    assert reply.headers["cache-control"] == "private, max-age=3600"
    assert "sandbox" in reply.headers["content-security-policy"]
    assert nextcloud.previews[-1] == (file_id, 128)


def test_files_without_preview_and_folders_give_not_found(api_client: TestClient) -> None:
    file_id = upload(api_client, "/dane.bin", b"\x00\x01")
    reply = api_client.get(f"{BASE}/files/thumbnail", params={"file_id": file_id}, headers=writer())
    assert reply.status_code == 404
    api_client.post(f"{BASE}/folders", json={"path": "/katalog"}, headers=writer())
    folder = api_client.get(f"{BASE}/files/info", params={"path": "/katalog"}, headers=writer())
    reply = api_client.get(
        f"{BASE}/files/thumbnail", params={"file_id": folder.json()["file_id"]}, headers=writer()
    )
    assert reply.status_code == 404


def test_thumbnail_size_is_bounded(api_client: TestClient) -> None:
    for size in (32, 2048):
        reply = api_client.get(
            f"{BASE}/files/thumbnail", params={"file_id": 1, "size": size}, headers=writer()
        )
        assert reply.status_code == 422


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
