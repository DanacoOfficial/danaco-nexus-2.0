# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_service_files.py
# Responsibility:   Tests the service file routes used by other Nexus services.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy usługowe plików na prawdziwym PostgreSQL, Valkey, clamd i lokalnym Nextcloud."""

import hashlib
from typing import Any

import sqlalchemy
from fastapi.testclient import TestClient

from support.fake_nextcloud import FakeNextcloud
from support.postgres import PostgresCluster
from support.tokens import bearer

ACCOUNT = "9c8b7a6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d"
BASE = f"/api/cloud/v1/internal/users/{ACCOUNT}"


def service(client_id: str) -> dict[str, str]:
    return bearer(scope="nexus.cloud.internal", sub=client_id, client_id=client_id)


def write(client: TestClient, client_id: str, target: str, content: bytes, **headers: str) -> Any:
    return client.post(
        f"{BASE}/files",
        content=content,
        headers={
            **service(client_id),
            "X-Target-Path": target,
            "Content-Type": "application/octet-stream",
            **headers,
        },
    )


def test_wallet_writes_reads_and_deletes_inside_its_root(
    internal_client: TestClient,
    nextcloud: FakeNextcloud,
    postgres_cluster: PostgresCluster,
    database_name: str,
) -> None:
    content = b"%PDF bilet"
    digest = hashlib.sha256(content).hexdigest()
    first = write(
        internal_client,
        "nexus-wallet-service",
        "/2026/bilet.pdf",
        content,
        **{"X-Content-Sha256": digest},
    )
    assert first.status_code == 201, first.text
    written = first.json()
    assert written["path"] == "/Wallet/2026/bilet.pdf"
    assert written["sha256"] == digest
    second = write(
        internal_client,
        "nexus-wallet-service",
        "/2026/bilet.pdf",
        content,
        **{"X-Conflict": "rename"},
    )
    assert second.json()["path"] == "/Wallet/2026/bilet (2).pdf"
    clash = write(internal_client, "nexus-wallet-service", "/2026/bilet.pdf", content)
    assert clash.status_code == 409
    wallet = service("nexus-wallet-service")
    meta = internal_client.get(f"{BASE}/files/{written['file_id']}", headers=wallet).json()
    assert meta["type"] == "file"
    assert len(meta["ancestor_ids"]) == 2
    assert meta["parent_id"] == meta["ancestor_ids"][0]
    body = internal_client.get(f"{BASE}/files/{written['file_id']}/content", headers=wallet)
    assert body.content == content
    quota = internal_client.get(f"{BASE}/quota", headers=wallet).json()
    assert quota["used_by_source"]["wallet"] == 2 * len(content)
    removed = internal_client.delete(
        f"{BASE}/files/{written['file_id']}", params={"mode": "permanent"}, headers=wallet
    )
    assert removed.status_code == 204
    assert "/Wallet/2026/bilet.pdf" not in nextcloud.accounts[ACCOUNT].tree
    assert nextcloud.accounts[ACCOUNT].trash == {}
    engine = sqlalchemy.create_engine(postgres_cluster.url(database_name))
    try:
        with engine.connect() as connection:
            audit = list(
                connection.execute(
                    sqlalchemy.text("SELECT action, actor_type, actor_id FROM app.audit_log")
                )
            )
    finally:
        engine.dispose()
    assert [tuple(row) for row in audit] == [
        ("file.deleted_permanently", "system", "nexus-wallet-service")
    ]


def test_service_limits_and_isolation(internal_client: TestClient) -> None:
    too_big = write(
        internal_client, "nexus-wallet-service", "/duzy.pdf", b"x" * (10 * 1024 * 1024 + 1)
    )
    assert too_big.status_code == 413
    infected = write(internal_client, "nexus-mail-service", "/eksport.eml", b"prefix nexusc suffix")
    assert infected.status_code == 422
    wrong_hash = write(
        internal_client, "nexus-mail-service", "/a.eml", b"a", **{"X-Content-Sha256": "0" * 64}
    )
    assert wrong_hash.status_code == 422
    mail = write(internal_client, "nexus-mail-service", "/a.eml", b"a").json()
    wallet = service("nexus-wallet-service")
    foreign = internal_client.get(f"{BASE}/files/{mail['file_id']}", headers=wallet)
    assert foreign.status_code == 404
    escape = write(internal_client, "nexus-mail-service", "/../Wallet/x.pdf", b"x")
    assert escape.status_code == 400
    forbidden = internal_client.delete(
        f"{BASE}/files/{mail['file_id']}", headers=service("nexus-mail-service")
    )
    assert forbidden.status_code == 403
    stranger = internal_client.get(f"{BASE}/quota", headers=service("nexus-unknown-service"))
    assert stranger.status_code == 403
    user = internal_client.get(f"{BASE}/quota", headers=bearer(scope="nexus.cloud.read"))
    assert user.status_code == 403


def test_photos_lists_folders_and_creates_them_idempotently(internal_client: TestClient) -> None:
    photos = service("nexus-photos-service")
    created = internal_client.post(f"{BASE}/folders", json={"path": "/2026/lato"}, headers=photos)
    assert created.status_code == 201, created.text
    again = internal_client.post(f"{BASE}/folders", json={"path": "/2026/lato"}, headers=photos)
    assert again.status_code == 200
    root = internal_client.post(f"{BASE}/folders", json={"path": "/"}, headers=photos).json()
    page = internal_client.get(
        f"{BASE}/files", params={"parent_id": root["file_id"], "limit": 1}, headers=photos
    ).json()
    assert [item["path"] for item in page["items"]] == ["/Zdjęcia/2026"]
    assert page["next_cursor"] is None
    refused = write(internal_client, "nexus-photos-service", "/x.jpg", b"x")
    assert refused.status_code == 403


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
