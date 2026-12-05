# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/test_migrations.py
# Responsibility:   Implements test_migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uruchamianie migracji modułu na prawdziwym PostgreSQL."""

import os
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from alembic import command
from builder_services import Cluster
from nexus_builder_api.migrate import build_config, main

PROBE_REVISION = '''# phase: expand
"""probe"""

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("probe", sa.Column("id", sa.Integer, primary_key=True), schema="builder")


def downgrade() -> None:
    op.drop_table("probe", schema="builder")
'''


@pytest.fixture
def versions(tmp_path: Path) -> Path:
    directory = tmp_path / "versions"
    directory.mkdir()
    (directory / "0001_probe.py").write_text(PROBE_REVISION, encoding="utf-8")
    return directory


@pytest.fixture
def migrator(
    monkeypatch: pytest.MonkeyPatch, cluster: Cluster, versions: Path
) -> Iterator[Cluster]:
    monkeypatch.setenv("DANACO_NEXUS_2_BUILDER_MIGRATOR_DATABASE_URL", cluster.url)
    monkeypatch.setenv("DANACO_NEXUS_2_BUILDER_MIGRATIONS_PATH", str(versions))
    yield cluster
    with psycopg.connect(cluster.conninfo, autocommit=True) as connection:
        connection.execute("DROP SCHEMA IF EXISTS builder CASCADE")


def _scalar(cluster: Cluster, query: str, *parameters: str) -> object:
    with psycopg.connect(cluster.conninfo) as connection:
        row = connection.execute(query, parameters).fetchone()
    return None if row is None else row[0]


def _tables(cluster: Cluster, schema: str, table: str) -> object:
    query = (
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = %s AND table_name = %s"
    )
    return _scalar(cluster, query, schema, table)


def test_upgrade_creates_schema_and_keeps_version_table_in_it(migrator: Cluster) -> None:
    assert main(["upgrade"]) == 0
    assert _scalar(migrator, "SELECT version_num FROM builder.alembic_version") == "0001"
    assert _tables(migrator, "builder", "probe") == 1
    assert _tables(migrator, "public", "alembic_version") == 0


def test_downgrade_to_base_removes_changes(migrator: Cluster) -> None:
    main(["upgrade"])
    assert main(["downgrade", "base"]) == 0
    assert _tables(migrator, "builder", "probe") == 0
    assert _scalar(migrator, "SELECT count(*) FROM builder.alembic_version") == 0


def test_current_and_heads_report_revision(
    migrator: Cluster, capsys: pytest.CaptureFixture[str]
) -> None:
    main(["upgrade"])
    assert main(["heads"]) == 0
    assert main(["current"]) == 0
    assert capsys.readouterr().out.count("0001") >= 2


def test_new_revision_template_carries_phase_header(tmp_path: Path, cluster: Cluster) -> None:
    directory = tmp_path / "new"
    directory.mkdir()
    command.revision(build_config(cluster.url, directory), message="Dodanie tabeli", rev_id="0002")
    created = next(directory.glob("0002_*.py"))
    assert created.read_text(encoding="utf-8").splitlines()[0] == "# phase: expand"


def test_missing_configuration_returns_configuration_code(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("DANACO_NEXUS_2_BUILDER_MIGRATOR_DATABASE_URL", raising=False)
    monkeypatch.delenv("CREDENTIALS_DIRECTORY", raising=False)
    monkeypatch.setenv("DANACO_NEXUS_2_BUILDER_MIGRATIONS_PATH", "/nie-uzywane")
    assert main(["upgrade"]) == 78
    assert "migratora" in capsys.readouterr().err


def test_offline_mode_is_refused(migrator: Cluster) -> None:
    config = build_config(migrator.url, Path(os.environ["DANACO_NEXUS_2_BUILDER_MIGRATIONS_PATH"]))
    with pytest.raises(RuntimeError, match="wyłącznie na połączeniu"):
        command.upgrade(config, "head", sql=True)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
