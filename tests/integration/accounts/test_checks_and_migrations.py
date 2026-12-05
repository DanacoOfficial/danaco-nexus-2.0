# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/accounts/test_checks_and_migrations.py
# Responsibility:   Implements test_checks_and_migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole zależności i migracje na prawdziwym PostgreSQL i Valkey."""

from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from alembic import command
from nexus_identity.checks import database_check, migrations_check, valkey_check
from nexus_identity.health import Check, CheckKind, HealthRegistry
from nexus_identity.migrate import build_config, main

from services import Cluster, ValkeyServer, free_port

REPOSITORY = Path(__file__).resolve().parents[3]
VERSIONS = REPOSITORY / "databases" / "migrations" / "accounts" / "versions"


async def passes(check: Check) -> bool:
    registry = HealthRegistry(refresh_seconds=10)
    registry.register("probe", check)
    await registry.refresh()
    return registry.ready(CheckKind.LIGHT)


@pytest.fixture
def migrator(monkeypatch: pytest.MonkeyPatch, cluster: Cluster) -> Iterator[Cluster]:
    monkeypatch.setenv("DANACO_NEXUS_2_IDENTITY_MIGRATOR_DATABASE_URL", cluster.url)
    monkeypatch.setenv("DANACO_NEXUS_2_IDENTITY_MIGRATIONS_PATH", str(VERSIONS))
    yield cluster
    with psycopg.connect(cluster.conninfo, autocommit=True) as connection:
        connection.execute("DROP SCHEMA IF EXISTS identity CASCADE")


def scalar(cluster: Cluster, query: str, *parameters: str) -> object:
    with psycopg.connect(cluster.conninfo) as connection:
        row = connection.execute(query, parameters).fetchone()
    return None if row is None else row[0]


def table_count(cluster: Cluster, schema: str, table: str) -> object:
    query = (
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = %s AND table_name = %s"
    )
    return scalar(cluster, query, schema, table)


async def test_database_check_passes_and_fails(cluster: Cluster) -> None:
    assert await passes(database_check(cluster.conninfo))
    assert not await passes(database_check(f"{cluster.conninfo} dbname=missing_database"))


async def test_valkey_check_passes_and_reports_outage(valkey: ValkeyServer) -> None:
    assert await passes(valkey_check(valkey.url, None))
    valkey.stop()
    assert not await passes(valkey_check(valkey.url, None))


async def test_valkey_check_fails_without_listener() -> None:
    assert not await passes(valkey_check(f"valkey://127.0.0.1:{free_port()}/0", None))


def test_upgrade_creates_schema_and_keeps_version_table_in_it(migrator: Cluster) -> None:
    assert main(["upgrade"]) == 0
    assert scalar(migrator, "SELECT version_num FROM identity.alembic_version") == "0001"
    assert table_count(migrator, "public", "alembic_version") == 0


async def test_migrations_check_follows_applied_revision(migrator: Cluster) -> None:
    assert not await passes(migrations_check(migrator.conninfo))
    main(["upgrade"])
    assert await passes(migrations_check(migrator.conninfo))
    main(["downgrade", "base"])
    assert not await passes(migrations_check(migrator.conninfo))


def test_downgrade_to_base_empties_version_table(migrator: Cluster) -> None:
    main(["upgrade"])
    assert main(["downgrade", "base"]) == 0
    assert scalar(migrator, "SELECT count(*) FROM identity.alembic_version") == 0


def test_current_and_heads_report_revision(
    migrator: Cluster, capsys: pytest.CaptureFixture[str]
) -> None:
    main(["upgrade"])
    assert main(["heads"]) == 0
    assert main(["current"]) == 0
    assert capsys.readouterr().out.count("0001") >= 2


def test_missing_migrations_directory_is_configuration_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_IDENTITY_MIGRATIONS_PATH", str(tmp_path / "missing"))
    assert main(["upgrade"]) == 78
    assert "Katalog migracji" in capsys.readouterr().err


def test_default_migrations_directory_is_relative_to_working_directory(
    monkeypatch: pytest.MonkeyPatch, migrator: Cluster
) -> None:
    monkeypatch.delenv("DANACO_NEXUS_2_IDENTITY_MIGRATIONS_PATH")
    monkeypatch.chdir(REPOSITORY)
    assert main(["upgrade"]) == 0


def test_new_revision_template_carries_phase_header(tmp_path: Path, cluster: Cluster) -> None:
    directory = tmp_path / "new"
    directory.mkdir()
    command.revision(build_config(cluster.url, directory), message="Dodanie tabeli", rev_id="0002")
    created = next(directory.glob("0002_*.py"))
    assert created.read_text(encoding="utf-8").splitlines()[0] == "# phase: expand"


def test_normalize_url_leaves_driver_url_unchanged() -> None:
    config = build_config("postgresql+psycopg://x@/db", VERSIONS)
    assert config.attributes["database_url"] == "postgresql+psycopg://x@/db"


def test_normalize_url_replaces_only_leading_scheme() -> None:
    config = build_config("postgresql://h/db?u=postgresql://", VERSIONS)
    assert config.attributes["database_url"] == "postgresql+psycopg://h/db?u=postgresql://"


def test_config_sets_alembic_options(tmp_path: Path) -> None:
    config = build_config("postgresql://h/db", tmp_path)
    assert config.get_main_option("path_separator") == "os"
    assert config.get_main_option("file_template") == "%(rev)s_%(slug)s"
    assert config.get_main_option("version_locations") == str(tmp_path)


def test_command_is_required() -> None:
    with pytest.raises(SystemExit):
        main([])

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
