# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostka klastra PostgreSQL produkcji Nexusa 2.0: konto, gniazda, ścieżki i limity z architektury 5.4."""

from __future__ import annotations

import json
import re
from pathlib import Path

from server.database_clusters import CLUSTERS, cluster_account
from server.system_settings import KATALOG_GNIAZD
from services.registry import KONTA_ZAJETE, wczytaj_rejestr
from services.units import renderuj_katalog
from services.values import wczytaj_wartosci

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "apps" / "services" / "templates" / "postgres-production"
VALUES = wczytaj_wartosci(ROOT / "apps" / "server" / "values-postgres-production.env")
NAME = "danaco-nexus-2-postgres-production.service"
CLUSTER = CLUSTERS["produkcja"]


def _unit() -> str:
    return renderuj_katalog(TEMPLATES, VALUES, None)[NAME]


def test_unit_name_matches_cluster_model() -> None:
    assert NAME == f"{CLUSTER.unit}.service"
    assert list(renderuj_katalog(TEMPLATES, VALUES, None)) == [NAME]


def test_account_port_and_socket_dir_match_registry_and_model() -> None:
    text = _unit()
    assert f"User={cluster_account(wczytaj_rejestr(), CLUSTER)}\n" in text
    assert f"-c port={CLUSTER.port} " in text
    assert f"unix_socket_directories={CLUSTER.socket_dir} " in text
    assert f"unix_socket_group={CLUSTER.socket_group} " in text
    assert CLUSTER.socket_dir == f"{KATALOG_GNIAZD}/production"
    assert "unix_socket_permissions=0770" in text
    assert "listen_addresses= " in text


def test_port_and_account_do_not_collide_with_nexus_1_0() -> None:
    zajete = json.loads(
        (ROOT / "apps" / "services" / "porty-zajete.json").read_text(encoding="utf-8")
    )["porty"]
    assert CLUSTER.port not in zajete
    assert VALUES["CLUSTER_ACCOUNT"] not in KONTA_ZAJETE
    assert not CLUSTER.unit.startswith("danaco-nexus-postgres")


def test_paths_outside_programs_point_to_nexus_2_0_or_run() -> None:
    text = _unit()
    assert "/danaco-nexus/danaco-projects/danaco-nexus-1.0" not in text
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
    ), foreign
    assert "RequiresMountsFor=/danaco-nexus/danaco-projects /danaco-nexus\n" in text


def test_limits_and_hardening_match_shared_services_table() -> None:
    lines = set(_unit().splitlines())
    assert {"MemoryHigh=6G", "MemoryMax=8G", "TasksMax=512", "MemorySwapMax=0"} <= lines
    assert {"NoNewPrivileges=true", "ProtectSystem=strict", "ProtectHome=true"} <= lines
    assert "OnFailure=danaco-nexus-2-powiadom@%n.service" in lines


def test_writable_only_data_and_sockets() -> None:
    writable = next(w for w in _unit().splitlines() if w.startswith("ReadWritePaths="))
    assert writable == f"ReadWritePaths={VALUES['CLUSTER_DATA_DIR']} {CLUSTER.socket_dir}"


def test_cluster_data_lives_in_production_environment() -> None:
    assert VALUES["CLUSTER_DATA_DIR"].startswith(
        "/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/production/nexus-home/"
    )
    assert VALUES["CLUSTER_CONFIG_DIR"].startswith(
        "/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/production/nexus-home/"
    )
