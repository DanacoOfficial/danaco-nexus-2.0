"""Przeniesienie baz przedsionka monolitu między dwoma prawdziwymi klastrami próbnymi."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from sandbox_cluster import AVAILABLE, sandbox_cluster
from server import database
from server.database_clusters import CLUSTERS
from server.database_psql import Connection, run_sql
from server.database_transfer import TransferError, plan, transfer

pytestmark = pytest.mark.skipif(not AVAILABLE, reason="brak programów PostgreSQL 18")

CREATE_LOGIN_ROLE_SQL = "CREATE ROLE nextcloud_test LOGIN PASSWORD 'haslo-probne-123'"


@pytest.fixture
def clusters() -> Iterator[tuple[Connection, Connection]]:
    with (
        sandbox_cluster(CLUSTERS["produkcja"], port=54395) as source,
        sandbox_cluster(CLUSTERS["przedsionki"], port=54394) as target,
    ):
        run_sql(source, "CREATE ROLE nexus_test_app LOGIN; " + CREATE_LOGIN_ROLE_SQL)
        run_sql(source, "CREATE DATABASE nexus_przedsionek OWNER nexus_test_app")
        run_sql(source, "CREATE DATABASE nextcloud_test OWNER nextcloud_test")
        run_sql(
            source,
            "CREATE TABLE zadania (id int); INSERT INTO zadania SELECT generate_series(1, 7)",
            "nexus_przedsionek",
        )
        run_sql(source, "ALTER TABLE zadania OWNER TO nexus_test_app", "nexus_przedsionek")
        run_sql(
            source,
            "CREATE TABLE oc_pliki (nazwa text); INSERT INTO oc_pliki VALUES ('a'), ('b')",
            "nextcloud_test",
        )
        yield source, target


def test_plan_changes_neither_source_nor_target(clusters: tuple[Connection, Connection]) -> None:
    source, target = clusters
    reports = plan(source, target)
    assert [r.database for r in reports] == ["nexus_przedsionek", "nextcloud_test"]
    assert reports[0].tables == {"public.zadania": 7}
    assert run_sql(
        target, "SELECT count(*) FROM pg_database WHERE datname = 'nexus_przedsionek'"
    ) == ["0"]
    assert run_sql(target, "SELECT count(*) FROM pg_roles WHERE rolname = 'nextcloud_test'") == [
        "0"
    ]


def test_transfer_restores_data_roles_and_password_hash(
    clusters: tuple[Connection, Connection],
) -> None:
    source, target = clusters
    reports = transfer(source, target)
    assert reports[0].tables == {"public.zadania": 7}
    assert run_sql(target, "SELECT count(*) FROM zadania", "nexus_przedsionek") == ["7"]
    assert run_sql(target, "SELECT count(*) FROM oc_pliki", "nextcloud_test") == ["2"]
    query = "SELECT rolpassword FROM pg_authid WHERE rolname = 'nextcloud_test'"
    assert run_sql(target, query) == run_sql(source, query)
    assert run_sql(target, "SELECT rolsuper FROM pg_roles WHERE rolname = 'nexus_test_app'") == [
        "f"
    ]


def test_source_stays_untouched(clusters: tuple[Connection, Connection]) -> None:
    source, target = clusters
    transfer(source, target)
    assert run_sql(source, "SELECT count(*) FROM zadania", "nexus_przedsionek") == ["7"]


def test_target_with_data_aborts_transfer(clusters: tuple[Connection, Connection]) -> None:
    source, target = clusters
    transfer(source, target)
    with pytest.raises(TransferError, match="ma już tabele"):
        transfer(source, target)


def test_source_without_database_is_skipped(clusters: tuple[Connection, Connection]) -> None:
    source, target = clusters
    run_sql(source, "DROP DATABASE nextcloud_test")
    reports = transfer(source, target)
    assert reports[1].steps == ["źródło nie ma tej bazy: pomijam"]


def test_transfer_command_only_plans_by_default(
    clusters: tuple[Connection, Connection],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, target = clusters
    monkeypatch.setattr(database, "connection", lambda registry, cluster, no_sudo: target)
    arguments = [
        "transfer",
        "--source-socket-dir",
        source.socket_dir,
        "--source-port",
        str(source.port),
        "--source-role",
        source.role,
    ]
    assert database.main(arguments) == 0
    assert "sam plan, nic nie zmieniono" in capsys.readouterr().out
    assert run_sql(target, "SELECT count(*) FROM pg_database WHERE datname = 'nextcloud_test'") == [
        "0"
    ]
    assert database.main([*arguments, "--execute"]) == 0
    assert "odtworzono, 1 tabel zgodnych" in capsys.readouterr().out
    assert run_sql(target, "SELECT count(*) FROM oc_pliki", "nextcloud_test") == ["2"]
