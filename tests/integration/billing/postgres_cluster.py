# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres_cluster.py
# Responsibility:   Implements postgres_cluster.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tymczasowy klaster PostgreSQL 18 na gnieździe uniksowym: role z `deploy/postgres/roles.sql`."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[3]
ROLES_SQL = ROOT / "deploy" / "billing" / "postgres" / "roles.sql"
DATABASE = "nexus_billing_test"
APP_ROLE = "nexus_billing_test_app"
MIGRATOR_ROLE = "nexus_billing_test_migrator"
PORT = "55433"


@dataclass(frozen=True)
class Cluster:
    socket_dir: str
    port: str

    def environment(self, role: str) -> dict[str, str]:
        return {
            "PGHOST": self.socket_dir,
            "PGPORT": self.port,
            "PGDATABASE": DATABASE,
            "PGUSER": role,
        }

    def psql(self, *arguments: str, database: str = "postgres", role: str = "postgres") -> str:
        result = subprocess.run(
            ["psql", "-X", "-v", "ON_ERROR_STOP=1", "-h", self.socket_dir, "-p", self.port,
             "-U", role, "-d", database, "-At", *arguments],
            check=True, capture_output=True, text=True,
        )  # fmt: skip
        return result.stdout


def _require(program: str) -> str:
    path = shutil.which(program)
    if path is None:
        pytest.fail(f"Brak programu {program} w PATH; testy PostgreSQL wymagają PostgreSQL 18.")
    return path


@pytest.fixture(scope="session")
def cluster() -> Iterator[Cluster]:
    initdb, pg_ctl = _require("initdb"), _require("pg_ctl")
    root = Path(tempfile.mkdtemp(prefix="billing-pg-", dir=os.environ.get("TMPDIR")))
    data, sockets = root / "data", root / "socket"
    sockets.mkdir()
    subprocess.run(
        [initdb, "-D", str(data), "-U", "postgres", "--auth=trust", "-E", "UTF8"],
        check=True, capture_output=True,
    )  # fmt: skip
    options = f"-k {sockets} -p {PORT} -c listen_addresses=''"
    subprocess.run(
        [pg_ctl, "-D", str(data), "-o", options, "-l", str(root / "log"), "-w", "start"],
        check=True, capture_output=True,
    )  # fmt: skip
    cluster = Cluster(str(sockets), PORT)
    cluster.psql(
        "-v", f"database={DATABASE}", "-v", f"app_role={APP_ROLE}",
        "-v", f"migrator_role={MIGRATOR_ROLE}", "-f", str(ROLES_SQL),
    )  # fmt: skip
    yield cluster
    subprocess.run([pg_ctl, "-D", str(data), "-m", "immediate", "stop"], check=False)
    shutil.rmtree(root, ignore_errors=True)


@pytest.fixture(scope="session")
def migrated(cluster: Cluster) -> Cluster:
    """Funkcja tworzy schemat przez `alembic upgrade head` rolą migratora na pustej bazie."""
    upgrade_head(cluster)
    return cluster


def upgrade_head(cluster: Cluster) -> subprocess.CompletedProcess[str]:
    return alembic(cluster, "upgrade", "head")


def alembic(cluster: Cluster, *arguments: str) -> subprocess.CompletedProcess[str]:
    environment = {**os.environ, **cluster.environment(MIGRATOR_ROLE)}
    return subprocess.run(
        ["python", "-m", "alembic", "-c", str(ROOT / "databases" / "migrations" / "billing" / "alembic.ini"), *arguments],
        check=False, capture_output=True, text=True, env=environment, cwd=ROOT,
    )  # fmt: skip


def app_url(cluster: Cluster) -> URL:
    """Funkcja zwraca adres bazy dla roli aplikacji na gnieździe uniksowym tymczasowego klastra."""
    return URL.create(
        "postgresql+asyncpg",
        username=APP_ROLE,
        database=DATABASE,
        port=int(cluster.port),
        query={"host": cluster.socket_dir},
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
