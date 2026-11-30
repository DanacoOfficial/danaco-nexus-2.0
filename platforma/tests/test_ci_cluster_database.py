# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Klaster próbny z plikami CI: rola nexus_ci, odmowy pg_hba, sprzątanie starych baz, kontrola."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

from ci_sandbox import ci_sandbox
from sandbox_cluster import AVAILABLE
from server import ci_cluster_ops
from server.ci_cluster import CI_ROLE, render_cleanup_sql
from server.database_psql import POSTGRESQL_PROGRAMS, Connection, PsqlError, run_sql

pytestmark = pytest.mark.skipif(not AVAILABLE, reason="brak programów PostgreSQL 18")

SEVEN_HOURS_S = 7 * 3600
CI_ROLE_FLAGS = "SELECT rolsuper, rolcreatedb FROM pg_roles WHERE rolname = 'nexus_ci'"


@pytest.fixture
def cluster() -> tuple[Connection, Path]:
    with ci_sandbox() as (admin, data_dir):
        ci_cluster_ops.ensure_role(admin)
        yield admin, data_dir


def _as_ci(admin: Connection) -> Connection:
    return Connection(admin.socket_dir, admin.port, CI_ROLE)


def _hold_session(connection: Connection, database: str) -> subprocess.Popen[bytes]:
    """Sesja psql zajmująca bazę, jak porzucony test, który nie zamknął połączenia."""
    process = subprocess.Popen(
        [
            str(POSTGRESQL_PROGRAMS / "usr/lib/postgresql/18/bin/psql"),
            "-X", "-h", connection.socket_dir, "-p", str(connection.port),
            "-U", connection.role, "-d", database, "-c", "SELECT pg_sleep(120)",
        ],
        env={**os.environ, "LD_LIBRARY_PATH": str(POSTGRESQL_PROGRAMS / "usr/lib/x86_64-linux-gnu")},
        stderr=subprocess.DEVNULL,
    )  # fmt: skip
    for _ in range(50):
        sessions = run_sql(connection, "SELECT datname FROM pg_stat_activity")
        if database in sessions:
            return process
        time.sleep(0.1)
    process.kill()
    raise AssertionError("sesja nie połączyła się z bazą")


def _age(admin: Connection, data_dir: Path, database: str, seconds: int) -> None:
    oid = run_sql(admin, "SELECT oid, datname FROM pg_database")
    oid = dict(row.split("|")[::-1] for row in oid)[database]
    version_file = data_dir / "base" / oid / "PG_VERSION"
    past = time.time() - seconds
    os.utime(version_file, (past, past))


def test_ci_role_creates_databases_without_superuser(cluster: tuple[Connection, Path]) -> None:
    admin, _ = cluster
    run_sql(_as_ci(admin), "CREATE DATABASE proba_1")
    assert run_sql(admin, CI_ROLE_FLAGS) == ["f|t"]
    with pytest.raises(PsqlError, match="permission denied"):
        run_sql(_as_ci(admin), "CREATE ROLE intruz")


def test_ensure_role_is_idempotent_and_restores_attributes(
    cluster: tuple[Connection, Path],
) -> None:
    admin, _ = cluster
    run_sql(admin, "ALTER ROLE nexus_ci NOCREATEDB SUPERUSER")
    ci_cluster_ops.ensure_role(admin)
    ci_cluster_ops.ensure_role(admin)
    assert run_sql(admin, CI_ROLE_FLAGS) == ["f|t"]


def test_other_roles_are_rejected_by_pg_hba(cluster: tuple[Connection, Path]) -> None:
    admin, _ = cluster
    run_sql(admin, "CREATE ROLE obcy LOGIN")
    with pytest.raises(PsqlError, match="no pg_hba.conf entry"):
        run_sql(Connection(admin.socket_dir, admin.port, "obcy"), "SELECT 1")


def test_cleanup_drops_only_databases_older_than_six_hours(
    cluster: tuple[Connection, Path],
) -> None:
    admin, data_dir = cluster
    run_sql(_as_ci(admin), "CREATE DATABASE stara")
    run_sql(_as_ci(admin), "CREATE DATABASE swieza")
    _age(admin, data_dir, "stara", SEVEN_HOURS_S)
    run_sql(admin, render_cleanup_sql())
    left = run_sql(admin, "SELECT datname FROM pg_database WHERE NOT datistemplate ORDER BY 1")
    assert left == ["postgres", "swieza"]


def test_cleanup_closes_sessions_of_abandoned_tests(cluster: tuple[Connection, Path]) -> None:
    admin, data_dir = cluster
    run_sql(_as_ci(admin), "CREATE DATABASE zajeta")
    _age(admin, data_dir, "zajeta", SEVEN_HOURS_S)
    holder = _hold_session(admin, "zajeta")
    try:
        run_sql(admin, render_cleanup_sql())
    finally:
        holder.kill()
        holder.wait()
    assert run_sql(admin, "SELECT 1 FROM pg_database WHERE datname = 'zajeta'") == []


def test_check_reports_unexpected_login_role(
    cluster: tuple[Connection, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    admin, _ = cluster
    monkeypatch.setattr(ci_cluster_ops, "WLASCICIEL_CI", admin.role)
    assert ci_cluster_ops.check(admin) == []
    run_sql(admin, "CREATE ROLE obcy LOGIN")
    assert ci_cluster_ops.check(admin) == ["nieoczekiwana rola z prawem logowania: obcy"]
