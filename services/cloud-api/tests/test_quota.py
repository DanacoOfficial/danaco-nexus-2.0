# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_quota.py
# Responsibility:   Tests the storage state route of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Stan przestrzeni ``/quota`` na prawdziwym PostgreSQL, Valkey i lokalnym Nextcloud."""

from typing import Any

import sqlalchemy
from fastapi.testclient import TestClient

from support.fake_nextcloud import FakeNextcloud
from support.postgres import PostgresCluster
from support.tokens import bearer

BASE = "/api/cloud/v1"
ACCOUNT = "8a9b0c1d-2e3f-4a5b-9c6d-7e8f9a0b1c2d"
OTHER = "1d2c3b4a-5f6e-4d7c-8b9a-0f1e2d3c4b5a"


def writer(sub: str = ACCOUNT) -> dict[str, str]:
    return bearer(scope="nexus.cloud.read nexus.cloud.write", sub=sub)


def put(client: TestClient, path: str, content: bytes, sub: str = ACCOUNT) -> None:
    reply = client.put(
        f"{BASE}/files/content", params={"path": path}, content=content, headers=writer(sub)
    )
    assert reply.status_code in (200, 201), reply.text


def rows(cluster: PostgresCluster, database: str, query: str) -> list[Any]:
    engine = sqlalchemy.create_engine(cluster.url(database))
    try:
        with engine.connect() as connection:
            return list(connection.execute(sqlalchemy.text(query)).mappings())
    finally:
        engine.dispose()


def test_quota_breaks_usage_down_by_source(
    api_client: TestClient,
    nextcloud: FakeNextcloud,
    postgres_cluster: PostgresCluster,
    database_name: str,
) -> None:
    for folder in ("/Zdjęcia", "/Wallet", "/docs"):
        api_client.post(f"{BASE}/folders", json={"path": folder}, headers=writer())
    put(api_client, "/Zdjęcia/a.jpg", b"x" * 300)
    put(api_client, "/Wallet/bilet.pdf", b"y" * 40)
    put(api_client, "/docs/a.txt", b"z" * 5)
    put(api_client, "/docs/a.txt", b"z" * 7)
    put(api_client, "/docs/b.txt", b"w" * 11)
    removed = api_client.post(
        f"{BASE}/files/delete", json={"paths": ["/docs/b.txt"]}, headers=writer()
    )
    assert removed.status_code == 200, removed.text
    nextcloud.accounts[ACCOUNT].quota = 1000
    reply = api_client.get(f"{BASE}/quota", headers=writer())
    assert reply.status_code == 200, reply.text
    state = reply.json()
    assert state["used_bytes"] == 347
    assert state["allowance_bytes"] == 1000
    assert state["available_bytes"] == 653
    assert state["limit_bytes"] is None
    assert state["state"] is None
    assert state["used_by_source"] == {
        "photos": 300,
        "chat": 0,
        "wallet": 40,
        "mail_exports": 0,
        "profile_backups": 0,
        "files": 7,
        "trash": 11,
        "versions": 5,
    }
    stored = rows(
        postgres_cluster,
        database_name,
        "SELECT user_id, measured_bytes, breakdown FROM app.storage_usage_reports",
    )
    assert [(row["user_id"], row["measured_bytes"]) for row in stored] == [(ACCOUNT, 347)]
    assert stored[0]["breakdown"]["wallet"] == 40


def test_quota_is_cached_for_thirty_seconds(api_client: TestClient) -> None:
    put(api_client, "/a.txt", b"a" * 10, OTHER)
    first = api_client.get(f"{BASE}/quota", headers=writer(OTHER)).json()
    put(api_client, "/b.txt", b"b" * 10, OTHER)
    second = api_client.get(f"{BASE}/quota", headers=writer(OTHER)).json()
    assert second == first
    assert first["allowance_bytes"] is None
    assert first["available_bytes"] is None


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
