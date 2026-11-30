# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostki klastra testowego CI: konto, port, gniazdo, limity, sprzątanie i ścieżki."""

from __future__ import annotations

import re
from pathlib import Path

from server import ci_cluster
from services.units import renderuj_katalog
from services.values import wczytaj_wartosci

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "apps" / "services" / "templates" / "postgres-ci"
VALUES = wczytaj_wartosci(ROOT / "apps" / "server" / "values-postgres-ci.env")
UNITS = renderuj_katalog(TEMPLATES, VALUES, None)
SERVICE = UNITS["danaco-nexus-2-postgres-ci.service"]
CLEANUP = UNITS["danaco-nexus-2-postgres-ci-cleanup.service"]
TIMER = UNITS["danaco-nexus-2-postgres-ci-cleanup.timer"]


def test_templates_render_exactly_three_units() -> None:
    assert sorted(UNITS) == [
        "danaco-nexus-2-postgres-ci-cleanup.service",
        "danaco-nexus-2-postgres-ci-cleanup.timer",
        "danaco-nexus-2-postgres-ci.service",
    ]


def test_values_match_cluster_model() -> None:
    assert VALUES["CLUSTER_DATA_DIR"] == str(ci_cluster.DATA_DIR)
    assert VALUES["CLUSTER_CONFIG_DIR"] == str(ci_cluster.CONFIG_DIR)
    assert VALUES["CLUSTER_SOCKET_DIR"] == ci_cluster.SOCKET_DIR
    assert VALUES["SOCKET_GROUP"] == ci_cluster.SOCKET_GROUP
    assert int(VALUES["CLUSTER_PORT"]) == ci_cluster.CI_PORT


def test_service_listens_only_on_socket_with_disposable_data_settings() -> None:
    assert "User=danaco-nexus-postgres-ci\n" in SERVICE
    assert "-c port=5435 -c listen_addresses= " in SERVICE
    assert "unix_socket_directories=/run/danaco-nexus-sockets/ci " in SERVICE
    assert "unix_socket_group=danaco-nexus-sockets-ci " in SERVICE
    assert "-c fsync=off -c synchronous_commit=off -c full_page_writes=off" in SERVICE


def test_limits_and_hardening_match_shared_services_table() -> None:
    lines = set(SERVICE.splitlines())
    assert {"MemoryHigh=3G", "MemoryMax=4G", "TasksMax=512", "MemorySwapMax=0"} <= lines
    assert {"NoNewPrivileges=true", "ProtectSystem=strict", "ProtectHome=true"} <= lines
    assert "OnFailure=danaco-nexus-2-powiadom@%n.service" in lines
    writable = next(w for w in lines if w.startswith("ReadWritePaths="))
    assert writable == f"ReadWritePaths={ci_cluster.DATA_DIR} {ci_cluster.SOCKET_DIR}"


def test_paths_outside_programs_point_to_project_or_run() -> None:
    for text in (SERVICE, CLEANUP):
        paths = set(re.findall(r"(?<![\w-])/(?:danaco[\w-]*|run)/[\w./-]*", text))
        foreign = {
            s
            for s in paths
            if not s.startswith(("/danaco-nexus/danaco-projects/", "/run/danaco-nexus-sockets/"))
        }
        assert all(
            s.startswith("/danaco-nexus/danaco-services/postgresql")
            or s in ("/danaco-nexus", "/danaco-nexus/danaco-projects")
            for s in foreign
        )
        assert "RequiresMountsFor=/danaco-nexus/danaco-projects /danaco-nexus\n" in text


def test_cleanup_runs_cleanup_sql_as_cluster_account_after_cluster() -> None:
    assert "User=danaco-nexus-postgres-ci\n" in CLEANUP
    assert "Requires=danaco-nexus-2-postgres-ci.service\n" in CLEANUP
    assert f"-f {ci_cluster.CONFIG_DIR}/cleanup.sql" in CLEANUP
    assert "-U danaco-nexus-postgres-ci -d postgres" in CLEANUP


def test_timer_runs_hourly_and_triggers_cleanup() -> None:
    assert "OnCalendar=hourly\n" in TIMER
    assert "Unit=danaco-nexus-2-postgres-ci-cleanup.service\n" in TIMER
    assert "WantedBy=timers.target\n" in TIMER
