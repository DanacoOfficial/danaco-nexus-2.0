# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/database_check.py
# Responsibility:   Implements database_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola `rola bazy`: role, bazy i reguły dostępu klastra zgodne z rejestrem składników.

Wykrywa superużytkownika z prawem logowania poza kontem klastra, role z uprawnieniami
administracyjnymi, role i bazy `nexus_*` spoza rejestru oraz rozbieżność działającego `pg_hba`
z plikiem wyrenderowanym z rejestru.
"""

from __future__ import annotations

from typing import Any

from .database_access import render_pg_hba
from .database_clusters import Cluster, cluster_account, cluster_databases
from .database_psql import Connection, run_sql

PREFIX = "nexus_"
RULES_QUERY = (
    "SELECT type || ' ' || array_to_string(database, ',') || ' ' || array_to_string(user_name, ',')"
    " || ' ' || auth_method || ' ' || coalesce(array_to_string(options, ' '), '')"
    " FROM pg_hba_file_rules WHERE error IS NULL"
)


def _expected(registry: list[dict[str, Any]], cluster: Cluster) -> tuple[set[str], set[str]]:
    databases = cluster_databases(registry, cluster)
    roles = {b.app_role for b in databases} | {
        b.migrator_role for b in databases if b.migrator_role
    }
    database_names = {b.database for b in databases}
    return roles, database_names


def _superusers(connection: Connection, account: str) -> list[str]:
    lines = run_sql(connection, "SELECT rolname FROM pg_roles WHERE rolsuper AND rolcanlogin")
    return [f"superużytkownik z logowaniem poza kontem klastra: {r}" for r in lines if r != account]


def _privileged_roles(connection: Connection) -> list[str]:
    lines = run_sql(
        connection,
        "SELECT rolname FROM pg_roles WHERE rolname LIKE 'nexus\\_%' AND "
        "(rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)",
    )
    return [f"rola z uprawnieniami administracyjnymi: {r}" for r in lines]


def _outside_registry(
    connection: Connection, roles: set[str], database_names: set[str]
) -> list[str]:
    queries = (
        ("rola", "SELECT rolname FROM pg_roles WHERE rolname LIKE 'nexus\\_%'", roles),
        ("baza", "SELECT datname FROM pg_database WHERE datname LIKE 'nexus\\_%'", database_names),
    )
    return [
        f"{kind} poza rejestrem: {name}"
        for kind, query, allowed in queries
        for name in run_sql(connection, query)
        if name not in allowed
    ]


def _rule(wiersz: str) -> tuple[str, ...]:
    return tuple(wiersz.split())


def _pg_hba_rules(
    connection: Connection, registry: list[dict[str, Any]], cluster: Cluster
) -> list[str]:
    expected_rules = {
        _rule(w)
        for w in render_pg_hba(registry, cluster).splitlines()
        if w and not w.startswith("#")
    }
    active_rules = {_rule(w) for w in run_sql(connection, RULES_QUERY)}
    errors = run_sql(
        connection,
        "SELECT line_number || ': ' || error FROM pg_hba_file_rules WHERE error IS NOT NULL",
    )
    problems = [f"błąd w pg_hba, wiersz {b}" for b in errors]
    problems += [
        f"brak reguły pg_hba: {' '.join(r)}" for r in sorted(expected_rules - active_rules)
    ]
    problems += [
        f"reguła pg_hba poza rejestrem: {' '.join(r)}"
        for r in sorted(active_rules - expected_rules)
    ]
    return problems


def check_cluster(
    connection: Connection, registry: list[dict[str, Any]], cluster: Cluster
) -> list[str]:
    """Lista problemów klastra; pusta oznacza wynik `OK`."""
    roles, database_names = _expected(registry, cluster)
    return [
        *_superusers(connection, cluster_account(registry, cluster)),
        *_privileged_roles(connection),
        *_outside_registry(connection, roles, database_names),
        *_pg_hba_rules(connection, registry, cluster),
    ]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
