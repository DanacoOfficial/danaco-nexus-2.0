# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_devices.py
# Responsibility:   Tests device WebDAV credentials and synchronisation information.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Poświadczenia WebDAV urządzeń i ``/sync-info`` na prawdziwym PostgreSQL i lokalnym Nextcloud."""

from typing import Any

import sqlalchemy
from fastapi.testclient import TestClient

from support.fake_nextcloud import FakeNextcloud
from support.postgres import PostgresCluster
from support.tokens import bearer

BASE = "/api/cloud/v1"
ACCOUNT = "4e5f6a7b-8c9d-4e0f-9a1b-2c3d4e5f6a7b"
DEVICE = "0f1e2d3c-4b5a-4968-8778-695a4b3c2d1e"
ROUTE = f"{BASE}/devices/{DEVICE}/webdav-credentials"


def writer() -> dict[str, str]:
    return bearer(scope="nexus.cloud.read nexus.cloud.write", sub=ACCOUNT)


def rows(cluster: PostgresCluster, database: str, query: str) -> list[Any]:
    engine = sqlalchemy.create_engine(cluster.url(database))
    try:
        with engine.connect() as connection:
            return list(connection.execute(sqlalchemy.text(query)).mappings())
    finally:
        engine.dispose()


def test_issue_rotate_and_revoke(
    api_client: TestClient,
    nextcloud: FakeNextcloud,
    postgres_cluster: PostgresCluster,
    database_name: str,
) -> None:
    first = api_client.post(ROUTE, headers=writer())
    assert first.status_code == 201, first.text
    assert first.headers["cache-control"] == "no-store"
    issued = first.json()
    assert issued["login"] == ACCOUNT
    assert issued["webdav_url"].endswith(f"/remote.php/dav/files/{ACCOUNT}/")
    passwords = nextcloud.accounts[ACCOUNT].app_passwords
    assert list(passwords) == [issued["app_password"]]
    assert passwords[issued["app_password"]].startswith(f"Nexus device {DEVICE} ")
    second = api_client.post(ROUTE, headers=writer())
    assert second.status_code == 201, second.text
    assert list(passwords) == [second.json()["app_password"]]
    stored = rows(
        postgres_cluster,
        database_name,
        "SELECT app_password_enc, revoked_at FROM app.device_webdav_credentials ORDER BY issued_at",
    )
    assert [row["revoked_at"] is None for row in stored] == [False, True]
    assert second.json()["app_password"].encode() not in bytes(stored[1]["app_password_enc"])
    removed = api_client.delete(ROUTE, headers=writer())
    assert removed.status_code == 204
    assert passwords == {}
    again = api_client.delete(ROUTE, headers=writer())
    assert again.status_code == 204
    audit = rows(postgres_cluster, database_name, "SELECT action FROM app.audit_log ORDER BY time")
    assert [row["action"] for row in audit] == [
        "device.webdav_credentials_issued",
        "device.webdav_credentials_revoked",
        "device.webdav_credentials_issued",
        "device.webdav_credentials_revoked",
    ]


def test_password_already_revoked_in_nextcloud(
    api_client: TestClient, nextcloud: FakeNextcloud
) -> None:
    issued = api_client.post(ROUTE, headers=writer())
    assert issued.status_code == 201, issued.text
    nextcloud.accounts[ACCOUNT].app_passwords.clear()
    assert api_client.delete(ROUTE, headers=writer()).status_code == 204


def test_device_routes_validate_input(api_client: TestClient) -> None:
    malformed = api_client.post(f"{BASE}/devices/urzadzenie/webdav-credentials", headers=writer())
    assert malformed.status_code == 422
    reader = bearer(scope="nexus.cloud.read", sub=ACCOUNT)
    assert api_client.post(ROUTE, headers=reader).status_code == 403


def test_sync_info(api_client: TestClient) -> None:
    reply = api_client.get(f"{BASE}/sync-info", headers=writer())
    assert reply.status_code == 200, reply.text
    info = reply.json()
    assert info["uid"] == ACCOUNT
    assert info["webdav_url"] == f"{info['server_url']}/remote.php/dav/files/{ACCOUNT}/"
    assert info["qr_payload"] == f"nc://login/server:{info['server_url']}"
    assert set(info["apps"]) == {"desktop", "android", "ios"}


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
