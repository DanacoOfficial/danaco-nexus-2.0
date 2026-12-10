# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Fixtures usługi: prawdziwy PostgreSQL, Valkey i clamd oraz lokalni wystawcy tokenów i
Nextcloud."""

import base64
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from nexus_cloud.app import create_api_app, create_internal_app
from nexus_cloud.runtime import Runtime
from nexus_cloud.settings import Settings
from support import clamd_instance, fake_nextcloud, postgres, tokens, valkey_instance
from support.clamd_instance import ClamdInstance
from support.fake_nextcloud import FakeNextcloud
from support.http_servers import FakeIdentity
from support.postgres import PostgresCluster
from support.valkey_instance import ValkeyInstance

MIGRATIONS = Path(__file__).resolve().parents[3] / "databases" / "migrations" / "cloud"
PROBE_USER = "readiness-probe"
PROBE_PASSWORD = "probe-password"  # noqa: S105 - hasło konta testowego na lokalnym serwerze
#: Klucz szyfrowania haseł kont w testach ma 32 bajty zakodowane w base64.
CONTENT_URL_KEY = "klucz-podpisu-adresow-tresci"
ACCOUNT_KEY = base64.b64encode(b"k" * 32).decode()


@pytest.fixture(scope="session")
def postgres_cluster() -> Iterator[PostgresCluster]:
    if not postgres.available():
        pytest.skip("brak initdb i pg_ctl w PATH")
    cluster = PostgresCluster()
    cluster.start()
    yield cluster
    cluster.destroy()


@pytest.fixture(scope="session")
def valkey_server() -> Iterator[ValkeyInstance]:
    if not valkey_instance.available():
        pytest.skip("brak valkey-server w PATH")
    instance = ValkeyInstance()
    instance.start()
    yield instance
    instance.destroy()


@pytest.fixture
def clamd_daemon() -> Iterator[ClamdInstance]:
    if not clamd_instance.available():
        pytest.skip("brak clamd")
    instance = ClamdInstance()
    instance.start()
    yield instance
    instance.destroy()


@pytest.fixture(scope="session")
def identity() -> Iterator[FakeIdentity]:
    server = FakeIdentity(tokens.JWKS)
    server.server.start()
    yield server
    server.server.stop()


@pytest.fixture
def nextcloud() -> Iterator[FakeNextcloud]:
    server = FakeNextcloud(PROBE_USER, PROBE_PASSWORD)
    server.server.start()
    yield server
    server.server.stop()


def migrate(cluster: PostgresCluster, database: str) -> None:
    """Funkcja uruchamia prawdziwe polecenie migracji z `nexus-release.toml` na świeżej bazie."""
    subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(MIGRATIONS / "alembic.ini"), "upgrade", "head"],
        check=True,
        capture_output=True,
        env={**cluster.environment(database), "PATH": "/usr/bin:/bin"},
    )


@pytest.fixture
def database_name(postgres_cluster: PostgresCluster) -> str:
    name = postgres_cluster.create_database()
    migrate(postgres_cluster, name)
    return name


def service_environment(
    tmp_path: Path,
    cluster: PostgresCluster,
    database: str,
    valkey: ValkeyInstance,
    daemon: ClamdInstance,
    identity: FakeIdentity,
    nextcloud: FakeNextcloud,
) -> dict[str, str]:
    database_file = tmp_path / "database-url"
    database_file.write_text(cluster.url(database), encoding="utf-8")
    probe_file = tmp_path / "probe-password"
    probe_file.write_text(PROBE_PASSWORD, encoding="utf-8")
    admin_file = tmp_path / "nextcloud-admin-password"
    admin_file.write_text(fake_nextcloud.ADMIN_PASSWORD, encoding="utf-8")
    key_file = tmp_path / "account-key"
    key_file.write_text(ACCOUNT_KEY, encoding="utf-8")
    content_key_file = tmp_path / "content-url-key"
    content_key_file.write_text(CONTENT_URL_KEY, encoding="utf-8")
    webhook_file = tmp_path / "webhook-secret"
    webhook_file.write_text(fake_nextcloud.WEBHOOK_SECRET, encoding="utf-8")
    return {
        "DANACO_NEXUS_2_ENVIRONMENT": "test",
        "DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET": valkey.socket,
        "DANACO_NEXUS_2_ISSUER": tokens.ISSUER,
        "DANACO_NEXUS_2_JWKS_URL": f"{identity.server.url}/.well-known/jwks.json",
        "DANACO_NEXUS_2_CLOUD_DATABASE_URL_FILE": str(database_file),
        "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_URL": nextcloud.server.url,
        "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_ADMIN_USER": fake_nextcloud.ADMIN_USER,
        "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_ADMIN_PASSWORD_FILE": str(admin_file),
        "DANACO_NEXUS_2_CLOUD_ACCOUNT_KEY_FILE": str(key_file),
        "DANACO_NEXUS_2_CLOUD_WEBHOOK_SECRET_FILE": str(webhook_file),
        "DANACO_NEXUS_2_CLOUD_CONTENT_URL_KEY_FILE": str(content_key_file),
        "DANACO_NEXUS_2_CLOUD_CLAMD_SOCKET": daemon.socket,
        "DANACO_NEXUS_2_CLOUD_PROBE_USER": PROBE_USER,
        "DANACO_NEXUS_2_CLOUD_PROBE_PASSWORD_FILE": str(probe_file),
        "DANACO_NEXUS_2_CLOUD_VERSION": "0.0.0-test",
    }


@pytest.fixture
def environment(
    tmp_path: Path,
    postgres_cluster: PostgresCluster,
    database_name: str,
    valkey_server: ValkeyInstance,
    clamd_daemon: ClamdInstance,
    identity: FakeIdentity,
    nextcloud: FakeNextcloud,
) -> dict[str, str]:
    identity.available = True
    return service_environment(
        tmp_path, postgres_cluster, database_name, valkey_server, clamd_daemon, identity, nextcloud
    )


@pytest.fixture
def settings(environment: dict[str, str]) -> Settings:
    return Settings.from_environment(environment)


@pytest.fixture
def runtime(settings: Settings) -> Iterator[Runtime]:
    resources = Runtime.open(settings)
    yield resources


def close_runtime(client: TestClient, runtime: Runtime) -> None:
    """Zasoby asynchroniczne zamyka się w pętli, w której były używane."""
    portal = client.portal
    assert portal is not None
    portal.call(runtime.close)


@contextmanager
def serving(app: FastAPI, runtime: Runtime) -> Iterator[TestClient]:
    """Klient w pętli, która po teście zamyka też zasoby usługi."""
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
        close_runtime(client, runtime)


@pytest.fixture
def api_client(runtime: Runtime) -> Iterator[TestClient]:
    with serving(create_api_app(runtime), runtime) as client:
        yield client


@pytest.fixture
def internal_client(runtime: Runtime) -> Iterator[TestClient]:
    with serving(create_internal_app(runtime), runtime) as client:
        yield client


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
