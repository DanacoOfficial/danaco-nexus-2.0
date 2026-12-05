# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_migrations.py
# Responsibility:   Implements test_check_migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Migracje wstecznie zgodne”: migracje fazy expand tylko addące."""

from __future__ import annotations

import pytest

from nexus_releases.gate.checks.migrations import phase, statements

from .conftest import check_notes, check_result, git


def migration(content: str, header: str = "-- phase: expand") -> dict[str, str]:
    return {"migrations/0001_a.sql": f"{header}\n{content}\n"}


@pytest.mark.parametrize(
    "content",
    [
        "CREATE TABLE a (id integer PRIMARY KEY);",
        "ALTER TABLE a ADD COLUMN b text;",
        "ALTER TABLE a ADD COLUMN b integer NOT NULL DEFAULT 0;",
        "ALTER TABLE a ADD COLUMN b text DEFAULT 'NOT NULL';",
        "CREATE INDEX CONCURRENTLY a_b ON a (b);",
        "CREATE UNIQUE INDEX CONCURRENTLY a_c ON a (c);",
        "-- komentarz DROP TABLE a;\nCREATE TABLE b (id integer); /* DROP */",
        "COMMENT ON TABLE a IS 'DROP TABLE';",
    ],
)
def test_additive_migrations_pass(create_repository, run_checks, content) -> None:
    report = run_checks(create_repository(migration(content)), 20)
    assert check_result(report, 20) == "green", check_notes(report, 20)


@pytest.mark.parametrize(
    ("content", "fragment"),
    [
        ("DROP TABLE a;", "niedodająca"),
        ("ALTER TABLE a DROP COLUMN b;", "inna niż dodanie"),
        ("ALTER TABLE a RENAME COLUMN b TO c;", "inna niż dodanie"),
        ("ALTER TABLE a ALTER COLUMN b SET NOT NULL;", "inna niż dodanie"),
        ("ALTER TABLE a ADD COLUMN b integer NOT NULL;", "NOT NULL bez DEFAULT"),
        ("ALTER TABLE a ADD COLUMN b integer NOT NULL DEFAULT NULL;", "NOT NULL bez DEFAULT"),
        ("CREATE INDEX a_b ON a (b);", "bez CONCURRENTLY"),
        ("UPDATE a SET b = 1;", "niedodająca"),
        ("CREATE TABLE a (id integer); DROP TABLE a;", "niedodająca"),
    ],
)
def test_non_additive_migrations_expand_are_red(
    create_repository, run_checks, content, fragment
) -> None:
    report = run_checks(create_repository(migration(content)), 20)
    assert check_result(report, 20) == "red"
    assert fragment in check_notes(report, 20)


def test_contract_and_data_phases_are_not_checked_for_additions(
    create_repository, run_checks
) -> None:
    files = migration("DROP TABLE a;", "-- phase: contract") | {
        "migrations/0002_b.sql": "-- phase: data\nUPDATE a SET b = 1;\n"
    }
    assert check_result(run_checks(create_repository(files), 20), 20) == "green"


@pytest.mark.parametrize("header", ["", "-- phase: unknown", "-- expand"])
def test_missing_phase_header(create_repository, run_checks, header) -> None:
    report = run_checks(create_repository(migration("CREATE TABLE a (id integer);", header)), 20)
    assert check_result(report, 20) == "red"
    assert "brak nagłówka" in check_notes(report, 20)


ALEMBIC_VALID = (
    "# phase: expand\nfrom alembic import op\nimport sqlalchemy as sa\n\n\ndef upgrade():\n"
    '    op.add_column("a", sa.Column("b", sa.Text(), nullable=True))\n'
    '    op.create_index("a_b", "a", ["b"], postgresql_concurrently=True)\n'
)


def test_alembic_valid(create_repository, run_checks) -> None:
    repo = create_repository({"migrations/versions/0001.py": ALEMBIC_VALID})
    report = run_checks(repo, 20)
    assert check_result(report, 20) == "green", check_notes(report, 20)


@pytest.mark.parametrize(
    ("swap", "fragment"),
    [
        ('op.drop_table("a")', "op.drop_"),
        ('op.alter_column("a", "b", nullable=False)', "op.alter_column"),
        ('op.add_column("a", sa.Column("c", sa.Text(), nullable=False))', "bez server_default"),
        ('op.create_index("x", "a", ["b"])', "bez postgresql_concurrently"),
    ],
)
def test_alembic_non_additive(create_repository, run_checks, swap, fragment) -> None:
    repo = create_repository({"migrations/versions/0001.py": ALEMBIC_VALID + f"    {swap}\n"})
    report = run_checks(repo, 20)
    assert check_result(report, 20) == "red"
    assert fragment in check_notes(report, 20)


def alembic(upgrade: str, downgrade: str = "    pass", header: str = "# phase: expand") -> dict:
    body = f"{header}\nfrom alembic import op\nimport sqlalchemy as sa\n\n\n"
    body += f"def upgrade():\n{upgrade}\n\n\ndef downgrade():\n{downgrade}\n"
    return {"migrations/versions/0001.py": body}


def test_downgrade_is_not_checked(create_repository, run_checks) -> None:
    files = alembic(
        '    op.add_column("a", sa.Column("b", sa.Text(), nullable=True))',
        '    op.drop_column("a", "b")\n    op.execute("SELECT 1")\n'
        '    op.create_index("a_b", "a", ["b"])',
    )
    report = run_checks(create_repository(files), 20)
    assert check_result(report, 20) == "green", check_notes(report, 20)


def test_marker_in_string_or_comment_is_not_an_operation(create_repository, run_checks) -> None:
    files = alembic(
        '    # op.drop_table("a")\n    note = "op.execute(1)"\n'
        '    op.add_column("a", sa.Column("b", sa.Text(), nullable=True))'
    )
    report = run_checks(create_repository(files), 20)
    assert check_result(report, 20) == "green", check_notes(report, 20)


CREATED_TABLE = '    op.create_table("b", sa.Column("id", sa.Integer(), primary_key=True))\n'


def test_index_on_table_created_in_same_migration_needs_no_concurrently(
    create_repository, run_checks
) -> None:
    files = alembic(CREATED_TABLE + '    op.create_index("b_id", "b", ["id"])')
    report = run_checks(create_repository(files), 20)
    assert check_result(report, 20) == "green", check_notes(report, 20)


def test_index_on_table_created_by_name_keyword_needs_no_concurrently(
    create_repository, run_checks
) -> None:
    files = alembic(
        '    op.create_table(table_name="b")\n    op.create_index("b_id", table_name="b", columns=["id"])'
    )
    assert check_result(run_checks(create_repository(files), 20), 20) == "green"


@pytest.mark.parametrize(
    "upgrade",
    [
        CREATED_TABLE + '    op.create_index("a_b", "a", ["b"])',
        '    op.create_index("b_id", "b", ["id"])\n' + CREATED_TABLE.rstrip("\n"),
        CREATED_TABLE + '    op.create_index("b_id", "b", ["id"], schema="s")',
        '    op.create_index("a_b", name_of_table, ["b"])',
    ],
)
def test_index_on_existing_or_later_created_table_needs_concurrently(
    create_repository, run_checks, upgrade
) -> None:
    report = run_checks(create_repository(alembic(upgrade)), 20)
    assert check_result(report, 20) == "red"
    assert "bez postgresql_concurrently" in check_notes(report, 20)


@pytest.mark.parametrize(
    ("upgrade", "fragment"),
    [
        ('    op.drop_column("a", "b")', "op.drop_"),
        ('    op.execute("UPDATE a SET b = 1")', "op.execute("),
        ('    op.rename_table("a", "c")', "op.rename_table"),
    ],
)
def test_dangerous_operations_in_upgrade_stay_red_even_with_created_table(
    create_repository, run_checks, upgrade, fragment
) -> None:
    report = run_checks(create_repository(alembic(CREATED_TABLE + upgrade)), 20)
    assert check_result(report, 20) == "red"
    assert fragment in check_notes(report, 20)


def test_contract_phase_alembic_is_not_checked(create_repository, run_checks) -> None:
    files = alembic('    op.drop_column("a", "b")', header="# phase: contract")
    assert check_result(run_checks(create_repository(files), 20), 20) == "green"


def test_alembic_without_upgrade_or_with_syntax_error_is_red(create_repository, run_checks) -> None:
    for content, fragment in (
        ("# phase: expand\nx = 1\n", "brak funkcji upgrade()"),
        ("# phase: expand\ndef upgrade(:\n", "nie jest poprawnym kodem"),
    ):
        report = run_checks(create_repository({"migrations/versions/0001.py": content}), 20)
        assert check_result(report, 20) == "red"
        assert fragment in check_notes(report, 20)


def test_without_migrations_is_skipped(create_repository, run_checks) -> None:
    assert check_result(run_checks(create_repository({"a": "x\n"}), 20), 20) == "skipped"


def test_helper_functions() -> None:
    assert phase("\n\n# phase: Expand\nx") == "expand"
    assert statements("a; -- b\n c ;") == ["A", "C"]


def _pull_request(repo, files: dict[str, str]) -> None:
    """Gałąź bazowa origin/main na stanie początkowym i commit PR z podanymi plikami."""
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    for name, content in files.items():
        (repo / name).write_text(content, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "zmiana PR")


def test_pull_request_checks_only_its_own_migrations(create_repository, run_checks) -> None:
    repo = create_repository(migration("UPDATE a SET b = 1;"))
    _pull_request(
        repo, {"migrations/0002_b.sql": "-- phase: expand\nCREATE TABLE b (id integer);\n"}
    )
    report = run_checks(repo, 20)
    assert check_result(report, 20) == "green", check_notes(report, 20)


def test_pull_request_with_non_additive_migration_is_red(create_repository, run_checks) -> None:
    repo = create_repository(migration("CREATE TABLE a (id integer);"))
    _pull_request(repo, {"migrations/0002_b.sql": "-- phase: expand\nDROP TABLE a;\n"})
    report = run_checks(repo, 20)
    assert check_result(report, 20) == "red"
    assert "0002_b.sql" in check_notes(report, 20)


def test_push_checks_all_migrations(create_repository, run_checks) -> None:
    repo = create_repository(migration("UPDATE a SET b = 1;"))
    _pull_request(
        repo, {"migrations/0002_b.sql": "-- phase: expand\nCREATE TABLE b (id integer);\n"}
    )
    assert check_result(run_checks(repo, 20, event="push"), 20) == "red"


def test_alembic_env_is_not_a_migration(create_repository, run_checks) -> None:
    files = migration("CREATE TABLE a (id integer);") | {
        "migrations/env.py": "def run():\n    pass\n"
    }
    report = run_checks(create_repository(files), 20)
    assert check_result(report, 20) == "green", check_notes(report, 20)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
