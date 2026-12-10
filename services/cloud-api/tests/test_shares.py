# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_shares.py
# Responsibility:   Tests the public link share routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Linki publiczne na prawdziwym PostgreSQL, Valkey, clamd i lokalnym Nextcloud."""

from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy
from fastapi.testclient import TestClient

from support.fake_nextcloud import DEFAULT_EXPIRE_DAYS, FakeNextcloud
from support.postgres import PostgresCluster
from support.tokens import bearer

BASE = "/api/cloud/v1"
OWNER = "0b6c2d1e-7f8a-4b9c-8d0e-1f2a3b4c5d6e"
OTHER = "5a4b3c2d-1e0f-4a9b-8c7d-6e5f4a3b2c1d"


def writer(sub: str = OWNER) -> dict[str, str]:
    return bearer(scope="nexus.cloud.read nexus.cloud.write", sub=sub)


def rows(cluster: PostgresCluster, database: str, query: str) -> list[Any]:
    engine = sqlalchemy.create_engine(cluster.url(database))
    try:
        with engine.connect() as connection:
            return list(connection.execute(sqlalchemy.text(query)).mappings())
    finally:
        engine.dispose()


def prepare(client: TestClient) -> None:
    client.post(f"{BASE}/folders", json={"path": "/docs"}, headers=writer())
    reply = client.put(
        f"{BASE}/files/content", params={"path": "/docs/a.txt"}, content=b"a", headers=writer()
    )
    assert reply.status_code == 201, reply.text


def test_link_share_life_cycle(
    api_client: TestClient,
    nextcloud: FakeNextcloud,
    postgres_cluster: PostgresCluster,
    database_name: str,
) -> None:
    prepare(api_client)
    tomorrow = (datetime.now(UTC).date() + timedelta(days=1)).isoformat()
    created = api_client.post(
        f"{BASE}/shares",
        json={
            "type": "link",
            "path": "/docs",
            "permission": "edit",
            "password": "dobre-haslo-1",
            "expires_on": tomorrow,
            "label": "Dla zespołu",
        },
        headers=writer(),
    )
    assert created.status_code == 201, created.text
    share = created.json()
    assert share["permission"] == "edit"
    assert share["has_password"] is True
    assert share["expires_on"] == tomorrow
    assert share["url"].startswith(nextcloud.server.url + "/s/")
    assert nextcloud.shares[int(share["share_id"])].permissions == 15
    listed = api_client.get(f"{BASE}/shares", params={"path": "/docs"}, headers=writer()).json()
    assert [item["share_id"] for item in listed] == [share["share_id"]]
    changed = api_client.patch(
        f"{BASE}/shares/{share['share_id']}",
        json={"permission": "read", "label": "Tylko odczyt"},
        headers=writer(),
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["permission"] == "read"
    assert changed.json()["label"] == "Tylko odczyt"
    removed = api_client.delete(f"{BASE}/shares/{share['share_id']}", headers=writer())
    assert removed.status_code == 204
    assert nextcloud.shares == {}
    audit = rows(postgres_cluster, database_name, "SELECT action, target_id FROM app.audit_log")
    assert [(row["action"], row["target_id"]) for row in audit] == [
        ("share.public_created", share["share_id"]),
        ("share.revoked", share["share_id"]),
    ]
    events = rows(
        postgres_cluster,
        database_name,
        "SELECT envelope FROM app.event_outbox ORDER BY created_at",
    )
    envelopes = [row["envelope"] for row in events]
    assert [envelope["type"] for envelope in envelopes] == [
        "cloud.share.created",
        "cloud.share.deleted",
    ]
    assert envelopes[0]["data"]["has_password"] is True
    assert envelopes[0]["data"]["share_type"] == "link"
    assert envelopes[1]["data"]["reason"] == "revoked"
    assert envelopes[0]["subject"] == OWNER


def test_default_expiration_comes_from_nextcloud(api_client: TestClient) -> None:
    prepare(api_client)
    created = api_client.post(
        f"{BASE}/shares", json={"type": "link", "path": "/docs/a.txt"}, headers=writer()
    )
    assert created.status_code == 201, created.text
    expected = datetime.now(UTC).date() + timedelta(days=DEFAULT_EXPIRE_DAYS)
    assert created.json()["expires_on"] == expected.isoformat()
    assert created.json()["permission"] == "read"
    assert created.json()["has_password"] is False


def test_share_validation(api_client: TestClient) -> None:
    prepare(api_client)
    today = datetime.now(UTC).date().isoformat()
    past = api_client.post(
        f"{BASE}/shares",
        json={"type": "link", "path": "/docs", "expires_on": today},
        headers=writer(),
    )
    assert past.status_code == 422
    short = api_client.post(
        f"{BASE}/shares",
        json={"type": "link", "path": "/docs", "password": "krotkie"},
        headers=writer(),
    )
    assert short.status_code == 422
    user = api_client.post(
        f"{BASE}/shares",
        json={"type": "user", "path": "/docs"},
        headers=writer(),
    )
    assert user.status_code == 422
    missing = api_client.post(
        f"{BASE}/shares", json={"type": "link", "path": "/none"}, headers=writer()
    )
    assert missing.status_code == 404


def test_shares_of_other_accounts_are_not_found(api_client: TestClient) -> None:
    prepare(api_client)
    created = api_client.post(
        f"{BASE}/shares", json={"type": "link", "path": "/docs"}, headers=writer()
    ).json()
    foreign = api_client.delete(f"{BASE}/shares/{created['share_id']}", headers=writer(OTHER))
    assert foreign.status_code == 404
    malformed = api_client.delete(f"{BASE}/shares/abc", headers=writer())
    assert malformed.status_code == 422


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
