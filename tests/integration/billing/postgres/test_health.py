# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres/test_health.py
# Responsibility:   Implements test_health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`/health/live` i `/health/ready` na prawdziwej bazie."""

from pathlib import Path

import pytest
from fastapi import FastAPI
from nexus_billing.app_public import create_app
from postgres_cluster import DATABASE, MIGRATOR_ROLE, Cluster
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from support import FakePriceLister, http_client, settings, verifier

pytestmark = pytest.mark.postgres


@pytest.fixture
def secrets_directory(tmp_path: Path) -> Path:
    (tmp_path / "service-key.pem").write_text("klucz testowy")
    return tmp_path


def application(database_url: URL, secrets: Path, migrations: Path, engine: AsyncEngine) -> FastAPI:
    config = settings(database_url, secrets, migrations, ("service-key.pem",))
    return create_app(config, engine=engine, verifier=verifier(), price_lister=FakePriceLister())


async def test_live_returns_ok(
    database_url: URL, secrets_directory: Path, migrations_directory: Path, engine: AsyncEngine
) -> None:
    app = application(database_url, secrets_directory, migrations_directory, engine)
    async with http_client(app) as http:
        response = await http.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_ready_returns_200_with_every_check_ok(
    database_url: URL, secrets_directory: Path, migrations_directory: Path, engine: AsyncEngine
) -> None:
    app = application(database_url, secrets_directory, migrations_directory, engine)
    async with http_client(app) as http:
        response = await http.get("/health/ready", params={"kind": "heavy"})
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "ok"
    assert (body["component"], body["environment"], body["version"]) == ("billing", "test", "1.2.3")
    assert [check["name"] for check in body["checks"]] == [
        "database",
        "secrets",
        "migrations",
        "database_role",
        "prices",
    ]
    assert all(check["ok"] for check in body["checks"])


async def test_ready_returns_503_when_secret_is_missing(
    database_url: URL, tmp_path: Path, migrations_directory: Path, engine: AsyncEngine
) -> None:
    app = application(database_url, tmp_path, migrations_directory, engine)
    async with http_client(app) as http:
        response = await http.get("/health/ready")
    assert response.status_code == 503
    failed = [check for check in response.json()["checks"] if not check["ok"]]
    assert [check["name"] for check in failed] == ["secrets"]
    assert "service-key.pem" in failed[0]["details"]


async def test_ready_returns_503_when_schema_is_outdated(
    migrated: Cluster,
    database_url: URL,
    secrets_directory: Path,
    migrations_directory: Path,
    engine: AsyncEngine,
) -> None:
    def set_version(version: str) -> None:
        migrated.psql(
            "-c",
            f"UPDATE alembic_version SET version_num = '{version}'",
            database=DATABASE,
            role=MIGRATOR_ROLE,
        )

    original = migrated.psql(
        "-c", "SELECT version_num FROM alembic_version", database=DATABASE, role=MIGRATOR_ROLE
    ).strip()
    set_version("0000")
    try:
        app = application(database_url, secrets_directory, migrations_directory, engine)
        async with http_client(app) as http:
            response = await http.get("/health/ready")
    finally:
        set_version(original)
    failed = [check["name"] for check in response.json()["checks"] if not check["ok"]]
    assert response.status_code == 503
    assert failed == ["migrations"]


async def test_ready_returns_503_when_database_is_unreachable(
    database_url: URL, secrets_directory: Path, migrations_directory: Path
) -> None:
    broken = create_async_engine(database_url.set(port=1))
    app = application(database_url, secrets_directory, migrations_directory, broken)
    async with http_client(app) as http:
        response = await http.get("/health/ready")
    await broken.dispose()
    assert response.status_code == 503
    assert response.json()["checks"][0] == {
        "name": "database",
        "ok": False,
        "warning": False,
        "details": "Baza nie odpowiada.",
    }

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
