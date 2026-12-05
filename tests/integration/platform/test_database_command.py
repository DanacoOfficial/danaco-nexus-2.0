# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/platform/test_database_command.py
# Responsibility:   Implements test_database_command.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `python -m server.database`: render plików dostępu, zakładanie baz i kontrola."""

from __future__ import annotations

import stat
from collections.abc import Iterator
from pathlib import Path

import pytest
from platform_server import database
from platform_server.database_clusters import CLUSTERS
from platform_server.database_psql import Connection, run_sql
from platform_server.registry import PLIK_REJESTRU
from sandbox_cluster import AVAILABLE, sandbox_cluster, sandbox_registry


def test_render_writes_files_of_both_clusters_with_mode_0640(tmp_path: Path) -> None:
    assert database.main(["render", "--to", str(tmp_path)]) == 0
    for cluster in CLUSTERS:
        for name in ("pg_hba.conf", "pg_ident.conf"):
            plik = tmp_path / cluster / name
            assert plik.is_file()
            assert stat.S_IMODE(plik.stat().st_mode) == 0o640


def test_render_check_detects_missing_and_matching_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        database.main(["render", "--cluster", "przedsionki", "--to", str(tmp_path), "--check"]) == 1
    )
    assert "render pg_hba.conf" in capsys.readouterr().out
    database.main(["render", "--cluster", "przedsionki", "--to", str(tmp_path)])
    assert (
        database.main(["render", "--cluster", "przedsionki", "--to", str(tmp_path), "--check"]) == 0
    )


def test_render_check_detects_manual_change(tmp_path: Path) -> None:
    database.main(["render", "--cluster", "przedsionki", "--to", str(tmp_path)])
    (tmp_path / "przedsionki" / "pg_hba.conf").write_text("local all all trust\n", encoding="utf-8")
    assert (
        database.main(["render", "--cluster", "przedsionki", "--to", str(tmp_path), "--check"]) == 1
    )


def test_create_for_component_without_database_fails(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert database.main(["create", "witryna", "--environment", "test"]) == 1
    assert "nie ma bazy" in capsys.readouterr().err


def test_create_for_unknown_environment_is_usage_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert database.main(["create", "home", "--environment", "staging"]) == 2
    assert "nieznane środowisko" in capsys.readouterr().err


def test_connection_uses_sudo_to_cluster_account_outside_it() -> None:
    registry = sandbox_registry(CLUSTERS["przedsionki"])
    regular = database.connection(registry, CLUSTERS["produkcja"], no_sudo=False)
    assert regular.prefix == ("sudo", "-n", "-u", "nexus-platform")
    assert database.connection(registry, CLUSTERS["produkcja"], no_sudo=True).prefix == ()


@pytest.fixture
def cluster(monkeypatch: pytest.MonkeyPatch) -> Iterator[Connection]:
    if not AVAILABLE:
        pytest.skip("brak programów PostgreSQL 18")
    with sandbox_cluster(CLUSTERS["przedsionki"], port=54397) as connection:
        monkeypatch.setattr(database, "connection", lambda registry, cluster, no_sudo: connection)
        yield connection


def test_create_and_check_on_sandbox_cluster(
    cluster: Connection, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        database,
        "wczytaj_rejestr",
        lambda path=PLIK_REJESTRU: sandbox_registry(CLUSTERS["przedsionki"]),
    )
    assert database.main(["create", "home", "--environment", "przedsionek", "--no-sudo"]) == 0
    assert "nexus_home_przedsionek_migrator" in capsys.readouterr().out
    assert database.main(["check", "--cluster", "przedsionki", "--no-sudo"]) == 0
    assert "rola bazy [przedsionki]: OK" in capsys.readouterr().out
    run_sql(cluster, "CREATE ROLE nexus_obca_app LOGIN CREATEDB")
    assert database.main(["check", "--cluster", "przedsionki", "--no-sudo"]) == 1
    assert "BŁĄD rola poza rejestrem: nexus_obca_app" in capsys.readouterr().out

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
