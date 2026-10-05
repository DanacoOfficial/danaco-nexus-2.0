"""Kontrola 20: migracje fazy expand tylko addące."""

from __future__ import annotations

import pytest

from nexus_releases.gate.checks.migrations import phase, statements

from .conftest import check_notes, check_result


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


def test_without_migrations_is_skipped(create_repository, run_checks) -> None:
    assert check_result(run_checks(create_repository({"a": "x\n"}), 20), 20) == "skipped"


def test_helper_functions() -> None:
    assert phase("\n\n# phase: Expand\nx") == "expand"
    assert statements("a; -- b\n c ;") == ["A", "C"]
