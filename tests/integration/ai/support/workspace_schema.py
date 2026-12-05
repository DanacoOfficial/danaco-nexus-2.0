# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/support/workspace_schema.py
# Responsibility:   Implements workspace_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pomoce testów schematu workspace: role platformy i baza z prawami migratora."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg
from builder_services import Cluster

VERSIONS = Path(__file__).resolve().parents[4] / "databases" / "migrations" / "ai" / "workspace" / "versions"
MIGRATOR = "nexus_workspace_migrator"
APP = "nexus_workspace_app"
MAINTENANCE = "nexus_workspace_maintenance"
ROLE_DEFINITIONS = {
    MIGRATOR: "LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEROLE",
    APP: "NOLOGIN NOSUPERUSER NOBYPASSRLS",
    MAINTENANCE: "NOLOGIN NOSUPERUSER NOBYPASSRLS",
}


def create_roles(cluster: Cluster, skip: tuple[str, ...] = ()) -> None:
    """Zakłada role tak, jak robi to platforma (bez superużytkownika)."""
    with psycopg.connect(cluster.conninfo, autocommit=True) as connection:
        for role, attributes in ROLE_DEFINITIONS.items():
            exists = connection.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
            if role not in skip and exists.fetchone() is None:
                connection.execute(f"CREATE ROLE {role} {attributes}")


def empty_database(cluster: Cluster, name: str) -> Cluster:
    """Tworzy pustą bazę z prawem tworzenia schematu dla migratora."""
    with psycopg.connect(cluster.conninfo, autocommit=True) as connection:
        connection.execute(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)")
        connection.execute(f"CREATE DATABASE {name}")
    created = Cluster(
        conninfo=cluster.conninfo.replace("dbname=postgres", f"dbname={name}"),
        url=cluster.url.replace("/postgres?", f"/{name}?"),
    )
    with psycopg.connect(created.conninfo, autocommit=True) as connection:
        connection.execute(f"GRANT CREATE ON DATABASE {name} TO {MIGRATOR}")
    return created


def as_migrator(cluster: Cluster) -> Cluster:
    """Funkcja zwraca adresy połączenia do tej samej bazy w roli migratora (właściciela
    schematu)."""
    return Cluster(
        conninfo=cluster.conninfo.replace("user=builder", f"user={MIGRATOR}"),
        url=cluster.url.replace("builder@", f"{MIGRATOR}@", 1),
    )


@contextmanager
def acting_as(
    cluster: Cluster, role: str, subject: str | None = None
) -> Iterator[psycopg.Connection[tuple[object, ...]]]:
    """Transakcja w roli bazy; z `subject` ustawia `app.sub` jak middleware żądania."""
    with psycopg.connect(cluster.conninfo) as connection:
        connection.execute(f"SET LOCAL ROLE {role}")
        if subject is not None:
            connection.execute("SELECT set_config('app.sub', %s, true)", (subject,))
        try:
            yield connection
        finally:
            connection.rollback()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
