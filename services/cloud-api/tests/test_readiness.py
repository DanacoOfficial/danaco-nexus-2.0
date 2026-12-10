# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_readiness.py
# Responsibility:   Implements test_readiness.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import tempfile
import time
from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb

from conftest import close_runtime, migrate, serving
from nexus_cloud.app import create_api_app
from nexus_cloud.runtime import Runtime
from nexus_cloud.settings import Settings
from support.clamd_instance import ClamdInstance
from support.events import provisioned_event
from support.fake_nextcloud import FakeNextcloud
from support.http_servers import FakeIdentity
from support.postgres import PostgresCluster

READY = "/health/ready"
EXPECTED_LIGHT_CHECKS = {
    "database", "nextcloud", "jwks", "event_bus", "clamd", "outbox_age", "group_lag"
}  # fmt: skip


def check_map(body: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {entry["name"]: entry for entry in body["checks"]}


def test_ready_ok_has_contract_shape(api_client: TestClient) -> None:
    response = api_client.get(READY, params={"kind": "light"})
    body = response.json()
    assert response.status_code == 200, body
    assert set(body) == {"status", "component", "environment", "version", "checks"}
    assert body["status"] == "ok"
    assert (body["component"], body["environment"], body["version"]) == (
        "cloud",
        "test",
        "0.0.0-test",
    )
    assert set(check_map(body)) == EXPECTED_LIGHT_CHECKS
    for entry in body["checks"]:
        assert set(entry) == {"name", "ok", "warning", "details"}
        assert entry["ok"] is True and entry["warning"] is False


def test_ready_defaults_to_light_kind(api_client: TestClient) -> None:
    assert set(check_map(api_client.get(READY).json())) == EXPECTED_LIGHT_CHECKS


def test_ready_rejects_unknown_kind(api_client: TestClient) -> None:
    assert api_client.get(READY, params={"kind": "other"}).status_code == 422


def test_ready_is_503_when_clamd_stops(api_client: TestClient, clamd_daemon: ClamdInstance) -> None:
    assert api_client.get(READY).status_code == 200
    clamd_daemon.stop()
    response = api_client.get(READY)
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "error"
    assert check_map(body)["clamd"]["ok"] is False
    assert check_map(body)["database"]["ok"] is True


def test_ready_is_503_when_nextcloud_is_in_maintenance(
    api_client: TestClient, nextcloud: FakeNextcloud
) -> None:
    nextcloud.maintenance = True
    response = api_client.get(READY)
    assert response.status_code == 503
    assert check_map(response.json())["nextcloud"]["details"] == "maintenance"
    nextcloud.maintenance = False
    nextcloud.installed = False
    assert check_map(api_client.get(READY).json())["nextcloud"]["details"] == "not_installed"


def test_ready_is_503_when_jwks_is_unavailable(
    api_client: TestClient, identity: FakeIdentity
) -> None:
    identity.available = False
    response = api_client.get(READY)
    assert response.status_code == 503
    assert check_map(response.json())["jwks"]["ok"] is False


def test_failure_details_do_not_leak_addresses_or_paths(
    api_client: TestClient, clamd_daemon: ClamdInstance, nextcloud: FakeNextcloud
) -> None:
    clamd_daemon.stop()
    nextcloud.server.stop()
    text = api_client.get(READY).text
    leaks = (
        clamd_daemon.socket,
        nextcloud.server.url,
        "127.0.0.1",
        tempfile.gettempdir(),
        "Traceback",
    )
    for secret in leaks:
        assert secret not in text


def test_heavy_kind_writes_and_removes_probe_file(
    api_client: TestClient, nextcloud: FakeNextcloud
) -> None:
    response = api_client.get(READY, params={"kind": "heavy"})
    assert response.status_code == 200, response.json()
    assert check_map(response.json())["storage_probe"]["ok"] is True
    assert nextcloud.files == {}


def test_heavy_kind_fails_when_storage_rejects_writes(
    api_client: TestClient, nextcloud: FakeNextcloud
) -> None:
    nextcloud.accept_writes = False
    response = api_client.get(READY, params={"kind": "heavy"})
    assert response.status_code == 503
    assert check_map(response.json())["storage_probe"]["details"] == "failed"
    assert api_client.get(READY, params={"kind": "light"}).status_code == 200


@pytest.fixture
def dedicated_cluster() -> Iterator[PostgresCluster]:
    """Własny klaster, bo test zatrzymuje bazę."""
    cluster = PostgresCluster()
    cluster.start()
    yield cluster
    cluster.destroy()


def test_ready_is_503_after_postgres_stops_and_recovers_after_start(
    dedicated_cluster: PostgresCluster,
    environment: dict[str, str],
    tmp_path: Any,
) -> None:
    database = dedicated_cluster.create_database()
    migrate(dedicated_cluster, database)
    url_file = tmp_path / "dedicated-url"
    url_file.write_text(dedicated_cluster.url(database), encoding="utf-8")
    runtime = Runtime.open(
        Settings.from_environment({**environment, "DANACO_NEXUS_2_CLOUD_DATABASE_URL_FILE": str(url_file)})
    )
    with TestClient(create_api_app(runtime), raise_server_exceptions=False) as client:
        assert client.get(READY).status_code == 200
        dedicated_cluster.stop()
        started = time.monotonic()
        response = client.get(READY)
        assert response.status_code == 503
        assert time.monotonic() - started < 10
        checks = check_map(response.json())
        assert checks["database"]["ok"] is False
        assert checks["outbox_age"]["ok"] is False
        dedicated_cluster.start()
        assert client.get(READY).status_code == 200
        close_runtime(client, runtime)


def insert_outbox_row(cluster: PostgresCluster, database: str, age_minutes: int) -> None:
    envelope = provisioned_event(f"age-{age_minutes}")
    with psycopg.connect(cluster.dsn(database), autocommit=True) as connection:
        connection.execute(
            "INSERT INTO app.event_outbox (id, stream, envelope, created_at) "
            "VALUES (%s, %s, %s, now() - make_interval(mins => %s))",
            (envelope["id"], "test:nexus:events:cloud", Jsonb(envelope), age_minutes),
        )


def test_old_outbox_row_gives_warning_then_failure(
    api_client: TestClient, postgres_cluster: PostgresCluster, database_name: str
) -> None:
    insert_outbox_row(postgres_cluster, database_name, 10)
    warned = check_map(api_client.get(READY).json())["outbox_age"]
    assert (warned["ok"], warned["warning"], warned["details"]) == (True, True, "aging")
    insert_outbox_row(postgres_cluster, database_name, 40)
    response = api_client.get(READY)
    assert response.status_code == 503
    assert check_map(response.json())["outbox_age"]["details"] == "too_old"


def test_jwks_without_keys_is_not_ready(api_client: TestClient, identity: FakeIdentity) -> None:
    original = identity.jwks
    identity.jwks = {"keys": []}
    try:
        response = api_client.get(READY)
    finally:
        identity.jwks = original
    assert response.status_code == 503
    assert check_map(response.json())["jwks"]["details"] == "invalid_response"


def test_heavy_kind_without_probe_account_is_not_ready(
    environment: dict[str, str], tmp_path: Any
) -> None:
    without_probe = {k: v for k, v in environment.items() if "PROBE" not in k}
    runtime = Runtime.open(Settings.from_environment(without_probe))
    with serving(create_api_app(runtime), runtime) as client:
        response = client.get(READY, params={"kind": "heavy"})
    assert response.status_code == 503
    assert check_map(response.json())["storage_probe"]["details"] == "not_configured"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
