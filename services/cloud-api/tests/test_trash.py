# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_trash.py
# Responsibility:   Tests the trash routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy kosza na prawdziwym PostgreSQL, Valkey, clamd i lokalnym Nextcloud."""

import json
import time
from datetime import UTC
from typing import Any

import sqlalchemy
from fastapi.testclient import TestClient

from nexus_cloud import audit
from support.fake_nextcloud import FakeNextcloud
from support.postgres import PostgresCluster
from support.tokens import bearer

BASE = "/api/cloud/v1"
OWNER = "0b6c2d1e-7f8a-4b9c-8d0e-1f2a3b4c5d6e"
OTHER = "5a4b3c2d-1e0f-4a9b-8c7d-6e5f4a3b2c1d"


def writer(sub: str = OWNER, auth_time: int | None = None) -> dict[str, str]:
    login = int(time.time()) if auth_time is None else auth_time
    return bearer(scope="nexus.cloud.read nexus.cloud.write", sub=sub, auth_time=login)


def audit_rows(cluster: PostgresCluster, database: str) -> list[Any]:
    engine = sqlalchemy.create_engine(cluster.url(database))
    try:
        with engine.connect() as connection:
            return list(
                connection.execute(
                    sqlalchemy.text("SELECT * FROM app.audit_log ORDER BY time, id")
                ).mappings()
            )
    finally:
        engine.dispose()


def put(client: TestClient, path: str, content: bytes) -> None:
    reply = client.put(
        f"{BASE}/files/content", params={"path": path}, content=content, headers=writer()
    )
    assert reply.status_code == 201, reply.text


def delete(client: TestClient, *paths: str) -> None:
    reply = client.post(f"{BASE}/files/delete", json={"paths": list(paths)}, headers=writer())
    assert reply.status_code == 200, reply.text


def trash(client: TestClient, sub: str = OWNER, **params: str) -> dict[str, object]:
    reply = client.get(f"{BASE}/trash", params=params, headers=writer(sub))
    assert reply.status_code == 200, reply.text
    page: dict[str, object] = reply.json()
    return page


def items(client: TestClient) -> dict[str, dict[str, object]]:
    listed = trash(client)["items"]
    assert isinstance(listed, list)
    return {item["original_path"]: item for item in listed}


def test_deleted_items_are_listed(api_client: TestClient) -> None:
    client = api_client
    client.post(f"{BASE}/folders", json={"path": "/docs"}, headers=writer())
    put(client, "/docs/a.txt", b"aaaa")
    put(client, "/note.txt", b"nn")
    delete(client, "/docs", "/note.txt")
    listed = items(client)
    assert set(listed) == {"/docs", "/note.txt"}
    assert listed["/docs"]["type"] == "folder"
    assert listed["/docs"]["size_bytes"] == 4
    assert listed["/note.txt"]["name"] == "note.txt"
    assert listed["/note.txt"]["type"] == "file"
    assert trash(client, OTHER)["items"] == []


def test_trash_pages(api_client: TestClient) -> None:
    for name in ("a", "b", "c"):
        put(api_client, f"/{name}.txt", b"x")
        delete(api_client, f"/{name}.txt")
    first = trash(api_client, limit="2")
    assert len(first["items"]) == 2  # type: ignore[arg-type]
    cursor = first["next_cursor"]
    assert isinstance(cursor, str)
    rest = trash(api_client, limit="2", cursor=cursor)
    assert len(rest["items"]) == 1  # type: ignore[arg-type]
    assert rest["next_cursor"] is None


def test_restore_returns_item_to_its_place(
    api_client: TestClient, nextcloud: FakeNextcloud
) -> None:
    api_client.post(f"{BASE}/folders", json={"path": "/docs"}, headers=writer())
    put(api_client, "/docs/a.txt", b"aaaa")
    delete(api_client, "/docs")
    item_id = items(api_client)["/docs"]["item_id"]
    restored = api_client.post(f"{BASE}/trash/{item_id}/restore", headers=writer())
    assert restored.status_code == 200, restored.text
    assert restored.json() == {"item_id": item_id, "original_path": "/docs"}
    assert nextcloud.account_files(OWNER)["/docs/a.txt"] == b"aaaa"
    assert items(api_client) == {}
    again = api_client.post(f"{BASE}/trash/{item_id}/restore", headers=writer())
    assert again.status_code == 404


def test_restore_checks_space(api_client: TestClient, nextcloud: FakeNextcloud) -> None:
    put(api_client, "/big.bin", b"0123456789")
    delete(api_client, "/big.bin")
    nextcloud.accounts[OWNER].quota = 4
    item_id = items(api_client)["/big.bin"]["item_id"]
    reply = api_client.post(f"{BASE}/trash/{item_id}/restore", headers=writer())
    assert reply.status_code == 429


def test_permanent_delete_and_empty(
    api_client: TestClient, postgres_cluster: PostgresCluster, database_name: str
) -> None:
    for name in ("a", "b"):
        put(api_client, f"/{name}.txt", b"x")
    delete(api_client, "/a.txt", "/b.txt")
    item_id = items(api_client)["/a.txt"]["item_id"]
    removed = api_client.delete(f"{BASE}/trash/{item_id}", headers=writer())
    assert removed.status_code == 204
    assert set(items(api_client)) == {"/b.txt"}
    missing = api_client.delete(f"{BASE}/trash/{item_id}", headers=writer())
    assert missing.status_code == 404
    dots = api_client.delete(f"{BASE}/trash/..", headers=writer())
    assert dots.status_code == 404
    stale = api_client.delete(f"{BASE}/trash", headers=writer(auth_time=int(time.time()) - 601))
    assert stale.status_code == 401
    assert stale.json()["reason"] == "reauthentication"
    assert set(items(api_client)) == {"/b.txt"}
    emptied = api_client.delete(f"{BASE}/trash", headers=writer())
    assert emptied.status_code == 204
    assert items(api_client) == {}
    rows = audit_rows(postgres_cluster, database_name)
    assert [row["action"] for row in rows] == ["file.deleted_permanently", "trash.emptied"]
    assert rows[0]["target_id"] == item_id
    assert rows[0]["subject_sub"] == OWNER
    assert rows[1]["details"] == {"items": 1}
    assert bytes(rows[0]["prev_hash"]) == audit.GENESIS
    assert bytes(rows[1]["prev_hash"]) == bytes(rows[0]["entry_hash"])
    for row in rows:
        document = {
            "id": str(row["id"]),
            "time": row["time"].astimezone(UTC).isoformat(),
            "component": "cloud",
            "action": row["action"],
            "outcome": "success",
            "actor_type": "user",
            "actor_id": OWNER,
            "subject_sub": OWNER,
            "request_id": None,
            "target_type": row["target_type"],
            "target_id": row["target_id"],
            "details": row["details"],
            "auth_context": row["auth_context"],
        }
        expected = audit.entry_hash(bytes(row["prev_hash"]), document)
        assert bytes(row["entry_hash"]) == expected, json.dumps(document)
    engine = sqlalchemy.create_engine(postgres_cluster.url(database_name))
    try:
        with engine.connect() as connection:
            published = [
                row.envelope
                for row in connection.execute(
                    sqlalchemy.text("SELECT envelope FROM app.event_outbox ORDER BY created_at")
                )
            ]
    finally:
        engine.dispose()
    assert [envelope["type"] for envelope in published] == ["cloud.file.purged"] * 2
    assert published[0]["data"]["trash_item_id"] == item_id
    assert published[0]["data"]["node_type"] == "file"
    assert published[0]["data"]["object_id"].isdigit()


def test_trash_write_requires_write_scope(api_client: TestClient) -> None:
    reader = bearer(scope="nexus.cloud.read", sub=OWNER)
    assert api_client.get(f"{BASE}/trash", headers=reader).status_code == 200
    assert api_client.delete(f"{BASE}/trash", headers=reader).status_code == 403


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
