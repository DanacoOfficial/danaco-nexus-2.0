# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/support/builder_schema.py
# Responsibility:   Implements builder_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pomoce testów schematu builder: role platformy, osobne bazy i praca w imieniu roli."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg
from builder_services import Cluster

VERSIONS = Path(__file__).resolve().parents[4] / "databases" / "migrations" / "ai" / "builder" / "versions"
ROLE_DEFINITIONS = {
    "nexus_builder_migrator": "NOLOGIN NOSUPERUSER NOBYPASSRLS",
    "builder_app": "NOLOGIN NOSUPERUSER NOBYPASSRLS",
    "builder_hosting": "NOLOGIN NOSUPERUSER NOBYPASSRLS",
    "builder_helper": "NOLOGIN NOSUPERUSER NOBYPASSRLS",
    "nexus_builder_maintenance": "NOLOGIN NOSUPERUSER BYPASSRLS",
}


def create_roles(cluster: Cluster, skip: tuple[str, ...] = ()) -> None:
    """Zakłada role tak, jak robi to platforma (bez superużytkownika)."""
    with psycopg.connect(cluster.conninfo, autocommit=True) as connection:
        for role, attributes in ROLE_DEFINITIONS.items():
            exists = connection.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
            if role not in skip and exists.fetchone() is None:
                connection.execute(f"CREATE ROLE {role} {attributes}")


def database(cluster: Cluster, name: str) -> Cluster:
    """Tworzy pustą bazę i zwraca napisy połączenia do niej."""
    with psycopg.connect(cluster.conninfo, autocommit=True) as connection:
        connection.execute(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)")
        connection.execute(f"CREATE DATABASE {name}")
    return Cluster(
        conninfo=cluster.conninfo.replace("dbname=postgres", f"dbname={name}"),
        url=cluster.url.replace("/postgres?", f"/{name}?"),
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
