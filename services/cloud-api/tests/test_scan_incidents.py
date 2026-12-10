# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_scan_incidents.py
# Responsibility:   Tests the malware incident log and the quarantine event.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wykrycia złośliwego oprogramowania na prawdziwym PostgreSQL i clamd."""

from typing import Any

import sqlalchemy
from fastapi.testclient import TestClient

from support.postgres import PostgresCluster
from support.tokens import bearer

ACCOUNT = "5d6e7f8a-9b0c-4d1e-8f2a-3b4c5d6e7f8a"
INFECTED = b"prefix nexusc suffix"


def rows(cluster: PostgresCluster, database: str, query: str) -> list[Any]:
    engine = sqlalchemy.create_engine(cluster.url(database))
    try:
        with engine.connect() as connection:
            return list(connection.execute(sqlalchemy.text(query)).mappings())
    finally:
        engine.dispose()


def test_rejected_upload_is_logged_and_published(
    api_client: TestClient, postgres_cluster: PostgresCluster, database_name: str
) -> None:
    reply = api_client.put(
        "/api/cloud/v1/files/content",
        params={"path": "/zly.bin"},
        content=INFECTED,
        headers=bearer(scope="nexus.cloud.read nexus.cloud.write", sub=ACCOUNT),
    )
    assert reply.status_code == 422
    incidents = rows(
        postgres_cluster,
        database_name,
        "SELECT id, user_id, file_id, channel, signature, action FROM app.scan_incidents",
    )
    assert len(incidents) == 1
    incident = incidents[0]
    assert (incident["user_id"], incident["file_id"], incident["channel"], incident["action"]) == (
        ACCOUNT,
        None,
        "api",
        "rejected",
    )
    events = rows(postgres_cluster, database_name, "SELECT envelope FROM app.event_outbox")
    envelope = events[0]["envelope"]
    assert envelope["type"] == "cloud.file.quarantined"
    assert envelope["subject"] == ACCOUNT
    assert envelope["data"] == {
        "object_id": str(incident["id"]),
        "signature": incident["signature"],
        "file_id": None,
        "channel": "api",
    }


def test_rejected_service_write_uses_service_channel(
    internal_client: TestClient, postgres_cluster: PostgresCluster, database_name: str
) -> None:
    client = "nexus-mail-service"
    reply = internal_client.post(
        f"/api/cloud/v1/internal/users/{ACCOUNT}/files",
        content=INFECTED,
        headers={
            **bearer(scope="nexus.cloud.internal", sub=client, client_id=client),
            "X-Target-Path": "/eksport.eml",
        },
    )
    assert reply.status_code == 422
    incidents = rows(postgres_cluster, database_name, "SELECT channel FROM app.scan_incidents")
    assert [row["channel"] for row in incidents] == ["service"]


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
