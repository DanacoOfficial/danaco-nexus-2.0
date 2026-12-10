# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_premium_extension_events.py
# Responsibility:   Tests the Premium funnel event route of Nexus Cloud.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zdarzenia lejka Premium na prawdziwym PostgreSQL i Valkey."""

from typing import Any

import sqlalchemy
from fastapi.testclient import TestClient

from support.postgres import PostgresCluster
from support.tokens import bearer

ROUTE = "/api/cloud/v1/premium-extension-events"
ACCOUNT = "2c3d4e5f-6a7b-4c8d-9e0f-1a2b3c4d5e6f"
BUSY_ACCOUNT = "7d8e9f0a-1b2c-4d3e-8f4a-5b6c7d8e9f0a"
TAB = "3b9d6f0e-1f7c-4c55-a0d2-9c1e7b5a4f21"


def reader(sub: str = ACCOUNT, **claims: Any) -> dict[str, str]:
    return bearer(scope="nexus.cloud.read", sub=sub, **claims)


def event(kind: str, extension_id: str = "cloud.file.summarize") -> dict[str, str]:
    return {"extension_id": extension_id, "kind": kind, "surface": "web", "session_id": TAB}


def envelopes(cluster: PostgresCluster, database: str) -> list[Any]:
    engine = sqlalchemy.create_engine(cluster.url(database))
    query = sqlalchemy.text("SELECT envelope FROM app.event_outbox ORDER BY created_at")
    try:
        with engine.connect() as connection:
            return [row.envelope for row in connection.execute(query)]
    finally:
        engine.dispose()


def test_free_account_events_reach_outbox_once_per_tab(
    api_client: TestClient, postgres_cluster: PostgresCluster, database_name: str
) -> None:
    for _ in range(2):
        reply = api_client.post(ROUTE, json=event("viewed"), headers=reader())
        assert reply.status_code == 202, reply.text
    reply = api_client.post(ROUTE, json=event("activated"), headers=reader())
    assert reply.status_code == 202, reply.text
    published = envelopes(postgres_cluster, database_name)
    assert [envelope["type"] for envelope in published] == [
        "cloud.premium_extension.viewed",
        "cloud.premium_extension.activated",
    ]
    assert published[0]["subject"] == ACCOUNT
    assert published[0]["data"] == {
        "extension_id": "cloud.file.summarize",
        "plan": "free",
        "surface": "web",
        "session_id": TAB,
    }
    assert published[1]["data"]["target"] == "offer"


def test_premium_account_activation_targets_service(
    api_client: TestClient, postgres_cluster: PostgresCluster, database_name: str
) -> None:
    body = event("activated", "cloud.file.extract_text")
    reply = api_client.post(ROUTE, json=body, headers=reader(nexus_plan="premium"))
    assert reply.status_code == 202, reply.text
    published = envelopes(postgres_cluster, database_name)
    assert published[0]["data"]["plan"] == "premium"
    assert published[0]["data"]["target"] == "service"


def test_points_outside_declaration_are_rejected(api_client: TestClient) -> None:
    unknown = api_client.post(ROUTE, json=event("viewed", "mail.inbox.agent"), headers=reader())
    assert unknown.status_code == 422
    assert unknown.json()["errors"][0]["pointer"] == "/extension_id"
    hidden = api_client.post(
        ROUTE, json=event("viewed", "cloud.file.extract_text"), headers=reader()
    )
    assert hidden.status_code == 422
    malformed = api_client.post(
        ROUTE, json={**event("viewed"), "session_id": "karta-1"}, headers=reader()
    )
    assert malformed.status_code == 422
    anonymous = api_client.post(ROUTE, json=event("viewed"))
    assert anonymous.status_code == 401


def test_account_rate_limit(api_client: TestClient) -> None:
    for _ in range(60):
        reply = api_client.post(ROUTE, json=event("activated"), headers=reader(BUSY_ACCOUNT))
        assert reply.status_code == 202, reply.text
    limited = api_client.post(ROUTE, json=event("activated"), headers=reader(BUSY_ACCOUNT))
    assert limited.status_code == 429
    assert limited.json()["limit_scope"] == "account"
    assert 1 <= int(limited.headers["Retry-After"]) <= 60


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
