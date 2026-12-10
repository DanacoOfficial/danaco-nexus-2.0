# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_nextcloud_events.py
# Responsibility:   Tests the Nextcloud webhook receiver and the cloud file events.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odbiór webhooków Nextclouda na prawdziwym PostgreSQL, Valkey i lokalnym Nextcloud."""

import dataclasses
from typing import Any

import sqlalchemy
from fastapi.testclient import TestClient

from nexus_cloud.runtime import Runtime
from support.fake_nextcloud import WEBHOOK_SECRET
from support.postgres import PostgresCluster
from support.tokens import bearer

ACCOUNT = "2f3e4d5c-6b7a-4980-a1b2-c3d4e5f6a7b8"
SERVICE = f"/api/cloud/v1/internal/users/{ACCOUNT}"
ROUTE = "/api/cloud/v1/internal/nextcloud-events"
WALLET = bearer(
    scope="nexus.cloud.internal", sub="nexus-wallet-service", client_id="nexus-wallet-service"
)
SECRET = {"X-Nexus-Webhook-Secret": WEBHOOK_SECRET}


def webhook(kind: str, **event: Any) -> dict[str, Any]:
    return {
        "user": {"uid": ACCOUNT, "displayName": "Konto"},
        "time": 1765360000,
        "event": {"class": f"OCP\\Files\\Events\\Node\\{kind}", **event},
    }


def node(file_id: int, path: str) -> dict[str, Any]:
    return {"id": file_id, "path": f"/{ACCOUNT}/files{path}"}


def envelopes(cluster: PostgresCluster, database: str) -> list[Any]:
    engine = sqlalchemy.create_engine(cluster.url(database))
    query = sqlalchemy.text("SELECT envelope FROM app.event_outbox ORDER BY created_at")
    try:
        with engine.connect() as connection:
            return [row.envelope for row in connection.execute(query)]
    finally:
        engine.dispose()


def test_file_life_cycle_events(
    internal_client: TestClient, postgres_cluster: PostgresCluster, database_name: str
) -> None:
    written = internal_client.post(
        f"{SERVICE}/files",
        content=b"%PDF",
        headers={**WALLET, "X-Target-Path": "/bilet.pdf", "Content-Type": "application/pdf"},
    ).json()
    file_id = written["file_id"]
    created = webhook("NodeCreatedEvent", node=node(file_id, "/Wallet/bilet.pdf"))
    for _ in range(2):
        assert internal_client.post(ROUTE, json=created, headers=SECRET).status_code == 204
    updated = webhook("NodeWrittenEvent", node=node(file_id, "/Wallet/bilet.pdf"))
    assert internal_client.post(ROUTE, json=updated, headers=SECRET).status_code == 204
    folder = internal_client.post(
        f"{SERVICE}/folders", json={"path": "/2026"}, headers=WALLET
    ).json()
    made = webhook("NodeCreatedEvent", node=node(folder["file_id"], "/Wallet/2026"))
    assert internal_client.post(ROUTE, json=made, headers=SECRET).status_code == 204
    removed = internal_client.delete(f"{SERVICE}/files/{file_id}", headers=WALLET)
    assert removed.status_code == 204
    deleted = webhook("NodeDeletedEvent", node=node(file_id, "/Wallet/bilet.pdf"))
    assert internal_client.post(ROUTE, json=deleted, headers=SECRET).status_code == 204
    published = envelopes(postgres_cluster, database_name)
    assert [envelope["type"] for envelope in published] == [
        "cloud.file.created",
        "cloud.file.updated",
        "cloud.folder.created",
        "cloud.file.deleted",
    ]
    assert all(envelope["source"] == "nexus-cloud/worker" for envelope in published)
    assert all(envelope["subject"] == ACCOUNT for envelope in published)
    first = published[0]["data"]
    assert first["object_id"] == str(file_id)
    assert first["size_bytes"] == 4
    assert first["parent_id"] == str(folder["parent_id"])
    assert published[1]["data"]["previous_etag"] == first["etag"]
    assert published[3]["data"]["trash_item_id"]
    assert published[3]["data"]["node_type"] == "file"


def test_rejected_and_ignored_webhooks(
    internal_client: TestClient,
    runtime: Runtime,
    postgres_cluster: PostgresCluster,
    database_name: str,
) -> None:
    created = webhook("NodeCreatedEvent", node=node(1, "/a.txt"))
    wrong = internal_client.post(ROUTE, json=created, headers={"X-Nexus-Webhook-Secret": "zly"})
    assert wrong.status_code == 401
    assert internal_client.post(ROUTE, json=created).status_code == 401
    stranger = {**created, "user": {"uid": "nc-admin"}}
    assert internal_client.post(ROUTE, json=stranger, headers=SECRET).status_code == 204
    internal_client.post(f"{SERVICE}/folders", json={"path": "/"}, headers=WALLET)
    outside = webhook("NodeCreatedEvent", node={"id": 5, "path": f"/{ACCOUNT}/cache/x"})
    assert internal_client.post(ROUTE, json=outside, headers=SECRET).status_code == 204
    assert envelopes(postgres_cluster, database_name) == []
    runtime.settings = dataclasses.replace(runtime.settings, webhook_secret=None)
    assert internal_client.post(ROUTE, json=created, headers=SECRET).status_code == 404


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
