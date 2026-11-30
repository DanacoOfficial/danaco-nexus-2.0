# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Klastry i dostęp do baz z rejestru: pg_hba, pg_ident, nazwy zgodne z tabelą 5.1.1."""

from __future__ import annotations

import re

import pytest

from server.database_access import render_pg_hba, render_pg_ident
from server.database_clusters import (
    CLUSTERS,
    cluster_account,
    cluster_databases,
    environment_cluster,
)
from server.errors import BladBlokady
from services.registry import BAZY_I_ROLE_ZAJETE, KONTA_ZAJETE, wczytaj_rejestr

REGISTRY = wczytaj_rejestr()
STAGING = CLUSTERS["przedsionki"]
PRODUCTION = CLUSTERS["produkcja"]


def _rule_lines(text: str) -> list[str]:
    return [w for w in text.splitlines() if w and not w.startswith("#")]


def test_clusters_have_ports_sockets_and_units_from_architecture() -> None:
    assert (PRODUCTION.port, STAGING.port) == (5436, 5434)
    assert STAGING.unit == "danaco-nexus-2-postgres-staging"
    assert PRODUCTION.unit == "danaco-nexus-2-postgres-production"
    assert STAGING.socket() == "/run/danaco-nexus-sockets/staging/.s.PGSQL.5434"
    assert PRODUCTION.socket() == "/run/danaco-nexus-sockets/production/.s.PGSQL.5436"
    assert PRODUCTION.socket_group == "danaco-nexus-sockets-production"


def test_cluster_account_is_shared_services_account_of_environment() -> None:
    assert cluster_account(REGISTRY, PRODUCTION) == "nexus-platform"
    assert cluster_account(REGISTRY, STAGING) == "danaco-nexus-platform-test"


def test_registry_without_shared_services_is_rejected() -> None:
    registry = [s for s in REGISTRY if s["id"] != "platforma"]
    with pytest.raises(BladBlokady, match="platforma"):
        cluster_account(registry, STAGING)


def test_cluster_environments_and_unknown_environment() -> None:
    assert environment_cluster("produkcja") is PRODUCTION
    assert environment_cluster("test") is STAGING
    assert environment_cluster("przedsionek") is STAGING
    with pytest.raises(BladBlokady, match="nieznane środowisko"):
        environment_cluster("staging")


def test_role_and_database_names_follow_convention_5_1_1() -> None:
    suffixes = {"produkcja": "", "test": "_test", "przedsionek": "_przedsionek"}
    for cluster in CLUSTERS.values():
        for database in cluster_databases(REGISTRY, cluster):
            suffix = suffixes[database.environment]
            id_kodu = next(s for s in REGISTRY if s["id"] == database.component)["id_kodu"]
            base = f"nexus_{id_kodu.replace('-', '_')}"
            assert database.database.startswith(base) and database.database.endswith(suffix)
            assert database.app_role == f"{database.database}_app"
            if database.migrator_role:
                assert database.migrator_role == f"{base}{suffix}_migrator"
            assert len(database.migrator_role or database.app_role) <= 63


def test_cluster_databases_do_not_mix_environments() -> None:
    produkcja = {b.environment for b in cluster_databases(REGISTRY, PRODUCTION)}
    przedsionki = {b.environment for b in cluster_databases(REGISTRY, STAGING)}
    assert produkcja == {"produkcja"}
    assert przedsionki == {"test", "przedsionek"}


def test_staging_pg_hba_has_pairs_of_own_environment_only() -> None:
    lines = _rule_lines(render_pg_hba(REGISTRY, STAGING))
    assert "local   nexus_home_test  nexus_home_test_app  peer map=nexus-home-test" in lines
    assert (
        "local   nexus_home_przedsionek  nexus_home_przedsionek_migrator  "
        "peer map=nexus-home-przedsionek"
    ) in lines
    assert not any("nexus_home_przedsionek_app" in w and "nexus_home_test " in w for w in lines)
    assert not any("nexus_home  " in w for w in lines)
    assert all(w.split()[0] == "local" for w in lines)


def test_staging_access_files_skip_names_of_current_system() -> None:
    occupied = BAZY_I_ROLE_ZAJETE | KONTA_ZAJETE
    for renderer in (render_pg_hba, render_pg_ident):
        tokens = {
            token.removeprefix("map=")
            for line in _rule_lines(renderer(REGISTRY, STAGING))
            for token in line.split()
        }
        assert not tokens & occupied, renderer.__name__
        assert "staging-monolith" not in tokens


def test_production_pg_hba_has_no_staging_databases() -> None:
    text = render_pg_hba(REGISTRY, PRODUCTION)
    assert "nexus_home  nexus_home_app  peer map=nexus-home" in text
    assert not re.search(r"_test|_przedsionek|nextcloud_test", text)
    assert "local   all  nexus-platform  peer" in text


def test_every_pg_hba_line_has_map_present_in_pg_ident() -> None:
    for cluster in CLUSTERS.values():
        hba = render_pg_hba(REGISTRY, cluster)
        quoted = render_pg_ident(REGISTRY, cluster)
        maps = {w.split()[0] for w in _rule_lines(quoted)}
        used = set(re.findall(r"map=(\S+)", hba))
        assert used == maps


def test_pg_ident_maps_account_to_app_and_migrator_roles_of_same_environment() -> None:
    lines = _rule_lines(render_pg_ident(REGISTRY, STAGING))
    assert "nexus-home-test  nexus-home-test  nexus_home_test_app" in lines
    assert "nexus-home-test  nexus-home-test  nexus_home_test_migrator" in lines
    assert not any("nexus-home-test " in w and "przedsionek_app" in w for w in lines)


def test_cloud_has_entries_for_nextcloud_database_without_migrator() -> None:
    lines = _rule_lines(render_pg_hba(REGISTRY, STAGING))
    nextcloud = [w for w in lines if "nexus_cloud_nextcloud_test" in w]
    assert nextcloud == [
        "local   nexus_cloud_nextcloud_test  nexus_cloud_nextcloud_test_app  peer map=nexus-cloud-test"
    ]
