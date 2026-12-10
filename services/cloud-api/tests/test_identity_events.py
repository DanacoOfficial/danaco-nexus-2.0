# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_identity_events.py
# Responsibility:   Tests the identity event handler of the cloud.events group.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zdarzenia ``identity.*`` w grupie ``cloud.events`` na prawdziwym PostgreSQL i lokalnym Nextcloud."""

from typing import Any

import sqlalchemy
from fastapi.testclient import TestClient
from nexus_api_contracts.contracts_data import load_json

from nexus_cloud import identity_events
from nexus_cloud.runtime import Runtime
from support.fake_nextcloud import FakeNextcloud
from support.postgres import PostgresCluster
from support.tokens import bearer

ACCOUNT = "7e8f9a0b-1c2d-4e3f-8a4b-5c6d7e8f9a0b"
PHONE = "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d"
LAPTOP = "6f5e4d3c-2b1a-4098-8776-655443322110"


def issue(client: TestClient, device: str) -> None:
    reply = client.post(
        f"/api/cloud/v1/devices/{device}/webdav-credentials",
        headers=bearer(scope="nexus.cloud.read nexus.cloud.write", sub=ACCOUNT),
    )
    assert reply.status_code == 201, reply.text


def deliver(
    client: TestClient,
    runtime: Runtime,
    event_type: str,
    changes: dict[str, Any],
    sub: str = ACCOUNT,
) -> None:
    """Funkcja dostarcza handlerowi kopertę z przykładu schematu z podmienionymi polami."""
    example = load_json(f"events/{event_type}.v1.json")["examples"][0]
    envelope = {**example, "subject": sub, "data": {**example["data"], **changes}}
    handle = identity_events.handler(runtime)

    async def apply() -> None:
        async with runtime.sessions() as session, session.begin():
            await handle(envelope, session)

    portal = client.portal
    assert portal is not None
    portal.call(apply)


def active(cluster: PostgresCluster, database: str) -> list[str]:
    engine = sqlalchemy.create_engine(cluster.url(database))
    query = sqlalchemy.text(
        "SELECT device_id::text FROM app.device_webdav_credentials WHERE revoked_at IS NULL"
    )
    try:
        with engine.connect() as connection:
            return sorted(connection.execute(query).scalars())
    finally:
        engine.dispose()


def test_device_and_credential_events_revoke_app_passwords(
    api_client: TestClient,
    runtime: Runtime,
    nextcloud: FakeNextcloud,
    postgres_cluster: PostgresCluster,
    database_name: str,
) -> None:
    issue(api_client, PHONE)
    issue(api_client, LAPTOP)
    deliver(api_client, runtime, "identity.device.revoked", {"device_id": PHONE})
    assert active(postgres_cluster, database_name) == [LAPTOP]
    assert len(nextcloud.accounts[ACCOUNT].app_passwords) == 1
    deliver(api_client, runtime, "identity.credentials.changed", {})
    assert active(postgres_cluster, database_name) == []
    assert nextcloud.accounts[ACCOUNT].app_passwords == {}
    deliver(api_client, runtime, "identity.credentials.changed", {})


def test_account_created_provisions_nextcloud_account(
    api_client: TestClient, runtime: Runtime, nextcloud: FakeNextcloud
) -> None:
    fresh = "0c1d2e3f-4a5b-4c6d-8e7f-8a9b0c1d2e3f"
    deliver(api_client, runtime, "identity.account.created", {}, sub=fresh)
    assert fresh in nextcloud.accounts
    deliver(api_client, runtime, "identity.session.created", {}, sub=fresh)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
