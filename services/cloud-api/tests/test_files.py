# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_files.py
# Responsibility:   Tests the file and folder routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy plików i folderów na prawdziwym PostgreSQL, Valkey, clamd i lokalnym Nextcloud."""

from typing import Any

import pytest
import sqlalchemy
from fastapi.testclient import TestClient

from support.fake_nextcloud import OCS_USERS, FakeNextcloud
from support.postgres import PostgresCluster
from support.tokens import bearer

BASE = "/api/cloud/v1"
OWNER = "0b6c2d1e-7f8a-4b9c-8d0e-1f2a3b4c5d6e"
OTHER = "5a4b3c2d-1e0f-4a9b-8c7d-6e5f4a3b2c1d"
BOTH = "nexus.cloud.read nexus.cloud.write"


def writer(sub: str = OWNER) -> dict[str, str]:
    return bearer(scope=BOTH, sub=sub)


def reader(sub: str = OWNER) -> dict[str, str]:
    return bearer(scope="nexus.cloud.read", sub=sub)


def upload(client: TestClient, path: str, content: bytes, **headers: str) -> Any:
    return client.put(
        f"{BASE}/files/content",
        params={"path": path},
        content=content,
        headers={**writer(), **headers},
    )


def test_first_request_provisions_account_once(
    api_client: TestClient, nextcloud: FakeNextcloud
) -> None:
    first = api_client.get(f"{BASE}/files", headers=reader())
    second = api_client.get(f"{BASE}/files", headers=reader())
    assert first.status_code == 200, first.text
    assert second.status_code == 200
    assert first.json() == {"items": [], "next_cursor": None}
    assert OWNER in nextcloud.accounts
    created = [item for item in nextcloud.requests if item == ("POST", OCS_USERS)]
    assert len(created) == 1


def test_account_password_is_stored_encrypted(
    api_client: TestClient,
    nextcloud: FakeNextcloud,
    postgres_cluster: PostgresCluster,
    database_name: str,
) -> None:
    assert api_client.get(f"{BASE}/files", headers=reader()).status_code == 200
    engine = sqlalchemy.create_engine(postgres_cluster.url(database_name))
    try:
        with engine.connect() as connection:
            stored = connection.execute(
                sqlalchemy.text("SELECT password_enc FROM app.cloud_accounts WHERE sub = :sub"),
                {"sub": OWNER},
            ).scalar_one()
    finally:
        engine.dispose()
    password = nextcloud.accounts[OWNER].password
    assert password.encode() not in bytes(stored)
    assert len(stored) == 12 + len(password) + 16


def test_accounts_are_isolated(api_client: TestClient, nextcloud: FakeNextcloud) -> None:
    assert upload(api_client, "/private.txt", b"tajne").status_code == 201
    listing = api_client.get(f"{BASE}/files", headers=reader(OTHER))
    assert listing.json()["items"] == []
    assert nextcloud.account_files(OWNER)["/private.txt"] == b"tajne"


def test_upload_download_and_overwrite(api_client: TestClient) -> None:
    created = upload(api_client, "/notes.txt", b"0123456789")
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["path"] == "/notes.txt"
    assert body["size_bytes"] == 10
    whole = api_client.get(f"{BASE}/files/content", params={"path": "/notes.txt"}, headers=reader())
    assert whole.status_code == 200
    assert whole.content == b"0123456789"
    assert whole.headers["content-disposition"].startswith("attachment;")
    assert whole.headers["x-content-type-options"] == "nosniff"
    part = api_client.get(
        f"{BASE}/files/content",
        params={"path": "/notes.txt", "inline": "true"},
        headers={**reader(), "Range": "bytes=2-4"},
    )
    assert part.status_code == 206
    assert part.content == b"234"
    assert "sandbox" in part.headers["content-security-policy"]
    assert part.headers["content-disposition"].startswith("inline;")
    beyond = api_client.get(
        f"{BASE}/files/content",
        params={"path": "/notes.txt"},
        headers={**reader(), "Range": "bytes=50-60"},
    )
    assert beyond.status_code == 400
    replaced = upload(api_client, "/notes.txt", b"new", **{"If-Match": body["etag"]})
    assert replaced.status_code == 200, replaced.text
    assert replaced.json()["file_id"] == body["file_id"]
    stale = upload(api_client, "/notes.txt", b"late", **{"If-Match": body["etag"]})
    assert stale.status_code == 412


@pytest.mark.parametrize("name", ["/page.html", "/logo.svg", "/tool.bin"])
def test_unsafe_types_are_never_inline(api_client: TestClient, name: str) -> None:
    assert upload(api_client, name, b"<script>alert(1)</script>").status_code == 201
    reply = api_client.get(
        f"{BASE}/files/content", params={"path": name, "inline": "true"}, headers=reader()
    )
    assert reply.headers["content-disposition"].startswith("attachment;")
    assert "sandbox" in reply.headers["content-security-policy"]


def test_infected_upload_is_rejected(api_client: TestClient, nextcloud: FakeNextcloud) -> None:
    reply = upload(api_client, "/infected.bin", b"prefix nexusc suffix")
    assert reply.status_code == 422
    assert reply.json()["type"].endswith("/validation-failed")
    assert ("PUT", f"/remote.php/dav/files/{OWNER}/infected.bin") not in nextcloud.requests


def test_folder_listing_pages(api_client: TestClient) -> None:
    assert (
        api_client.post(f"{BASE}/folders", json={"path": "/docs"}, headers=writer()).status_code
        == 201
    )
    for index in range(3):
        assert upload(api_client, f"/docs/{index}.txt", b"x").status_code == 201
    first = api_client.get(f"{BASE}/files", params={"path": "/docs", "limit": 2}, headers=reader())
    page = first.json()
    assert [item["name"] for item in page["items"]] == ["0.txt", "1.txt"]
    assert page["next_cursor"] is not None
    rest = api_client.get(
        f"{BASE}/files",
        params={"path": "/docs", "limit": 2, "cursor": page["next_cursor"]},
        headers=reader(),
    ).json()
    assert [item["name"] for item in rest["items"]] == ["2.txt"]
    assert rest["next_cursor"] is None
    info = api_client.get(f"{BASE}/files/info", params={"path": "/docs"}, headers=reader()).json()
    assert info["type"] == "folder"
    assert info["size_bytes"] == 3


def test_existing_folder_conflicts(api_client: TestClient) -> None:
    api_client.post(f"{BASE}/folders", json={"path": "/docs"}, headers=writer())
    again = api_client.post(f"{BASE}/folders", json={"path": "/docs"}, headers=writer())
    assert again.status_code == 409
    orphan = api_client.post(f"{BASE}/folders", json={"path": "/missing/child"}, headers=writer())
    assert orphan.status_code == 409


def test_move_copy_and_delete(api_client: TestClient, nextcloud: FakeNextcloud) -> None:
    api_client.post(f"{BASE}/folders", json={"path": "/a"}, headers=writer())
    upload(api_client, "/a/file.txt", b"abc")
    upload(api_client, "/other.txt", b"zzz")
    moved = api_client.patch(
        f"{BASE}/files", json={"path": "/a", "new_path": "/b"}, headers=writer()
    )
    assert moved.status_code == 200, moved.text
    assert moved.json()["path"] == "/b"
    clash = api_client.patch(
        f"{BASE}/files", json={"path": "/other.txt", "new_path": "/b/file.txt"}, headers=writer()
    )
    assert clash.status_code == 409
    into_itself = api_client.patch(
        f"{BASE}/files", json={"path": "/b", "new_path": "/b/inner"}, headers=writer()
    )
    assert into_itself.status_code == 400
    copied = api_client.post(
        f"{BASE}/files/copy",
        json={"path": "/b/file.txt", "new_path": "/copy.txt"},
        headers=writer(),
    )
    assert copied.status_code == 201
    tree = nextcloud.account_files(OWNER)
    assert tree["/copy.txt"] == b"abc"
    assert "/a/file.txt" not in tree
    deleted = api_client.post(
        f"{BASE}/files/delete", json={"paths": ["/b", "/b", "/copy.txt"]}, headers=writer()
    )
    assert deleted.json() == {"deleted": ["/b", "/copy.txt"]}
    assert set(nextcloud.account_files(OWNER)) == {"/", "/other.txt"}
    missing = api_client.post(f"{BASE}/files/delete", json={"paths": ["/b"]}, headers=writer())
    assert missing.status_code == 404


def test_quota_exceeded_maps_to_plan_limit(
    api_client: TestClient, nextcloud: FakeNextcloud
) -> None:
    api_client.get(f"{BASE}/files", headers=reader())
    nextcloud.accounts[OWNER].quota = 4
    reply = upload(api_client, "/big.bin", b"0123456789")
    assert reply.status_code == 429
    assert reply.json()["type"].endswith("/plan-limit-exceeded")
    assert reply.json()["limit_name"] == "storage.bytes"


def test_unsafe_paths_are_rejected(api_client: TestClient) -> None:
    for path in ["/../etc/passwd", "/a/\x00b", "/" + "x" * 256]:
        reply = api_client.get(f"{BASE}/files/info", params={"path": path}, headers=reader())
        assert reply.status_code == 400, path
    root = api_client.get(f"{BASE}/files/content", params={"path": "/"}, headers=reader())
    assert root.status_code == 400
    cursor = api_client.get(f"{BASE}/files", params={"cursor": "!!!"}, headers=reader())
    assert cursor.status_code == 400


def test_write_requires_write_scope(api_client: TestClient) -> None:
    denied = api_client.put(
        f"{BASE}/files/content", params={"path": "/x.txt"}, content=b"x", headers=reader()
    )
    assert denied.status_code == 403
    anonymous = api_client.get(f"{BASE}/files")
    assert anonymous.status_code == 401


def test_missing_file_is_not_found(api_client: TestClient) -> None:
    reply = api_client.get(f"{BASE}/files/info", params={"path": "/none.txt"}, headers=reader())
    assert reply.status_code == 404
    content = api_client.get(
        f"{BASE}/files/content", params={"path": "/none.txt"}, headers=reader()
    )
    assert content.status_code == 404


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
