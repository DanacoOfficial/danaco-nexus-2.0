# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Pliki klastra testowego CI: pg_hba, pg_ident, rola, sprzątanie i polecenie render."""

from __future__ import annotations

from pathlib import Path

from server import ci_cluster, ci_cluster_command
from server.ci_cluster import CI_ROLE, IDENT_MAP

EXPECTED_RUNNERS = ("danaco-nexus-ci", "danaco-nexus-releases", "danaco-nexus-build")


def test_runner_accounts_come_from_pipeline_accounts() -> None:
    assert ci_cluster.runner_accounts() == EXPECTED_RUNNERS


def test_pg_hba_allows_only_cluster_account_and_ci_role() -> None:
    rules = [w for w in ci_cluster.render_pg_hba().splitlines() if w and not w.startswith("#")]
    assert rules == [
        "local   all  danaco-nexus-postgres-ci  peer",
        f"local   all  {CI_ROLE}  peer map={IDENT_MAP}",
    ]


def test_pg_ident_maps_each_runner_to_ci_role() -> None:
    lines = [w for w in ci_cluster.render_pg_ident().splitlines() if w and not w.startswith("#")]
    assert lines == [f"{IDENT_MAP}  {account}  {CI_ROLE}" for account in EXPECTED_RUNNERS]


def test_role_has_createdb_without_privileges() -> None:
    sql = ci_cluster.render_role_sql()
    assert "LOGIN CREATEDB NOSUPERUSER NOCREATEROLE NOREPLICATION NOBYPASSRLS" in sql
    assert sql.count("CREATE ROLE") == 1
    assert "ALTER ROLE nexus_ci" in sql


def test_cleanup_sql_drops_databases_older_than_six_hours() -> None:
    sql = ci_cluster.render_cleanup_sql()
    assert "interval '6 hours'" in sql
    assert "NOT datistemplate AND datname <> 'postgres'" in sql
    assert sql.rstrip().endswith("\\gexec")


def test_cluster_directories_stay_in_project_and_run() -> None:
    assert str(ci_cluster.DATA_DIR).startswith("/danaco-nexus/danaco-projects/danaco-nexus-2.0/")
    assert str(ci_cluster.CONFIG_DIR).startswith("/danaco-nexus/danaco-projects/danaco-nexus-2.0/")
    assert ci_cluster.SOCKET_DIR == "/run/danaco-nexus-sockets/ci"
    assert ci_cluster.SOCKET_GROUP == "danaco-nexus-sockets-ci"


def test_render_command_writes_and_checks_files(tmp_path: Path) -> None:
    assert ci_cluster_command.main(["render", "--to", str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(ci_cluster.config_files())
    assert ci_cluster_command.main(["render", "--to", str(tmp_path), "--check"]) == 0
    (tmp_path / "pg_hba.conf").write_text("local all all trust\n", encoding="utf-8")
    assert ci_cluster_command.main(["render", "--to", str(tmp_path), "--check"]) == 1
