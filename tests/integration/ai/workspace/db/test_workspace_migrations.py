# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/workspace/db/test_workspace_migrations.py
# Responsibility:   Implements test_workspace_migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Migracje schematu workspace na pustej bazie, w obie strony, oraz polecenie migratora."""

import importlib
from collections.abc import Iterator

import psycopg
import pytest
from alembic import command
from builder_services import Cluster
from nexus_workspace_api import migrate
from nexus_workspace_api.migrate import build_config, main
from workspace_schema import (
    APP,
    MAINTENANCE,
    VERSIONS,
    as_migrator,
    create_roles,
    empty_database,
)

EXPECTED_TABLES = {
    "alembic_version",
    "audit_log",
    "code_projects",
    "code_sessions",
    "event_outbox",
    "invitations",
    "members",
    "privacy_requests",
    "processed_events",
    "workspace_resources",
    "workspaces",
}


def _tables(cluster: Cluster) -> set[str]:
    query = "SELECT table_name FROM information_schema.tables WHERE table_schema = 'workspace'"
    with psycopg.connect(cluster.conninfo) as connection:
        return {row[0] for row in connection.execute(query)}


def _scalar(cluster: Cluster, query: str) -> object:
    with psycopg.connect(cluster.conninfo) as connection:
        row = connection.execute(query).fetchone()
    return None if row is None else row[0]


@pytest.fixture
def blank(cluster: Cluster) -> Iterator[Cluster]:
    yield empty_database(cluster, "migrations_check")


def test_upgrade_head_creates_ten_tables_and_version_table(blank: Cluster) -> None:
    command.upgrade(build_config(as_migrator(blank).url, VERSIONS), "head")
    assert _tables(blank) == EXPECTED_TABLES
    assert _scalar(blank, "SELECT version_num FROM workspace.alembic_version") == "0004"


def test_downgrade_base_removes_everything_and_upgrade_repeats(blank: Cluster) -> None:
    config = build_config(as_migrator(blank).url, VERSIONS)
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    assert _tables(blank) == {"alembic_version"}
    assert _scalar(blank, "SELECT count(*) FROM workspace.alembic_version") == 0
    functions = "SELECT count(*) FROM pg_proc WHERE pronamespace = 'workspace'::regnamespace"
    assert _scalar(blank, functions) == 0
    command.upgrade(config, "head")
    assert _tables(blank) == EXPECTED_TABLES


@pytest.mark.parametrize("missing", [APP, MAINTENANCE])
def test_missing_platform_role_stops_migration_with_its_name(
    cluster: Cluster, missing: str
) -> None:
    with psycopg.connect(cluster.conninfo, autocommit=True) as connection:
        connection.execute(f"ALTER ROLE {missing} RENAME TO {missing}_renamed")
    try:
        target = empty_database(cluster, "roles_check")
        config = build_config(as_migrator(target).url, VERSIONS)
        with pytest.raises(RuntimeError, match=missing):
            command.upgrade(config, "head")
    finally:
        with psycopg.connect(cluster.conninfo, autocommit=True) as connection:
            connection.execute(f"ALTER ROLE {missing}_renamed RENAME TO {missing}")
        create_roles(cluster)


def test_command_runs_upgrade_current_heads_and_downgrade(
    monkeypatch: pytest.MonkeyPatch, blank: Cluster, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_WORKSPACE_MIGRATOR_DATABASE_URL", as_migrator(blank).url)
    monkeypatch.setenv("DANACO_NEXUS_2_WORKSPACE_MIGRATIONS_PATH", str(VERSIONS))
    assert main(["upgrade"]) == 0
    assert main(["current"]) == 0
    assert main(["heads"]) == 0
    assert capsys.readouterr().out.count("0004") >= 2
    assert main(["downgrade", "base"]) == 0
    assert _tables(blank) == {"alembic_version"}


def test_url_from_credentials_directory(
    monkeypatch: pytest.MonkeyPatch, blank: Cluster, tmp_path_factory: pytest.TempPathFactory
) -> None:
    credentials = tmp_path_factory.mktemp("credentials")
    (credentials / "migrator-database-url").write_text(as_migrator(blank).url + "\n")
    monkeypatch.delenv("DANACO_NEXUS_2_WORKSPACE_MIGRATOR_DATABASE_URL", raising=False)
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(credentials))
    monkeypatch.setenv("DANACO_NEXUS_2_WORKSPACE_MIGRATIONS_PATH", str(VERSIONS))
    assert main(["upgrade", "0001"]) == 0
    assert _scalar(blank, "SELECT version_num FROM workspace.alembic_version") == "0001"


@pytest.mark.parametrize(
    "missing", ["DANACO_NEXUS_2_WORKSPACE_MIGRATOR_DATABASE_URL", "DANACO_NEXUS_2_WORKSPACE_MIGRATIONS_PATH"]
)
def test_missing_configuration_returns_configuration_code(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], missing: str
) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_WORKSPACE_MIGRATOR_DATABASE_URL", "postgresql://nieuzywany/baza")
    monkeypatch.setenv("DANACO_NEXUS_2_WORKSPACE_MIGRATIONS_PATH", "/nie-uzywane")
    monkeypatch.delenv("CREDENTIALS_DIRECTORY", raising=False)
    monkeypatch.delenv(missing)
    assert main(["upgrade"]) == 78
    assert missing in capsys.readouterr().err


def test_credentials_directory_without_file_counts_as_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    monkeypatch.delenv("DANACO_NEXUS_2_WORKSPACE_MIGRATOR_DATABASE_URL", raising=False)
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path_factory.mktemp("empty")))
    monkeypatch.setenv("DANACO_NEXUS_2_WORKSPACE_MIGRATIONS_PATH", "/nie-uzywane")
    assert main(["upgrade"]) == 78


def test_offline_mode_is_refused(blank: Cluster) -> None:
    config = build_config(as_migrator(blank).url, VERSIONS)
    with pytest.raises(RuntimeError, match="wyłącznie na połączeniu"):
        command.upgrade(config, "head", sql=True)


def test_url_scheme_is_normalized_for_psycopg(blank: Cluster) -> None:
    config = build_config("postgresql://u@h/d", VERSIONS)
    assert config.attributes["database_url"] == "postgresql+psycopg://u@h/d"
    config = build_config("postgresql+psycopg://u@h/d", VERSIONS)
    assert config.attributes["database_url"] == "postgresql+psycopg://u@h/d"


def test_command_module_exposes_entry_point_and_environment_directory() -> None:
    reloaded = importlib.reload(migrate)
    assert callable(reloaded.main)
    assert reloaded.CONFIGURATION_ERROR_EXIT_CODE == 78
    assert (reloaded.ENV_DIRECTORY / "env.py").is_file()


def test_config_uses_os_path_separator_and_plain_file_template() -> None:
    config = build_config("postgresql://u@h/d?application_name=postgresql://", VERSIONS)
    assert config.get_main_option("path_separator") == "os"
    assert config.get_main_option("file_template") == "%(rev)s_%(slug)s"
    assert config.attributes["database_url"].count("postgresql+psycopg://") == 1


def test_subcommand_is_required() -> None:
    with pytest.raises(SystemExit):
        main([])

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
