# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/database_sql.py
# Responsibility:   Implements database_sql.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zakładanie baz i ról składnika w klastrze: bez superużytkownika, idempotentnie.

Rola aplikacji ma tylko DML w schemacie `app`; rola migracji jest właścicielem bazy i schematu `app`
(DDL). Baza dodatkowa (Nextcloud) nie ma roli migracji: jej właścicielem jest rola aplikacji.
"""

from __future__ import annotations

import re

from .database_clusters import ComponentDatabase
from .database_psql import Connection, run_sql
from .errors import BladBlokady

NAME_PATTERN = re.compile(r"[a-z][a-z0-9_]{0,62}")
ROLE_ATTRIBUTES = "LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS"
APP_SCHEMA = "app"


def identifier(name: str) -> str:
    if not NAME_PATTERN.fullmatch(name):
        raise BladBlokady(f"niedozwolona nazwa w SQL: {name!r}")
    return f'"{name}"'


def query_by_name(connection: Connection, query: str, name: str) -> list[str]:
    """Zapytanie z symbolem `{name}` w literale; nazwa przechodzi walidację przed podstawieniem."""
    identifier(name)
    return run_sql(connection, query.format(name=name))


def _exists(connection: Connection, query: str, name: str) -> bool:
    return bool(query_by_name(connection, query, name))


def database_exists(connection: Connection, name: str) -> bool:
    return _exists(connection, "SELECT 1 FROM pg_database WHERE datname = '{name}'", name)


def role_exists(connection: Connection, name: str) -> bool:
    return _exists(connection, "SELECT 1 FROM pg_roles WHERE rolname = '{name}'", name)


def _create_role(connection: Connection, role: str) -> None:
    quoted = identifier(role)
    exists = role_exists(connection, role)
    verb = "ALTER" if exists else "CREATE"
    run_sql(connection, f"{verb} ROLE {quoted} {ROLE_ATTRIBUTES};")


def _create_database(connection: Connection, database: str, owner: str) -> None:
    if not database_exists(connection, database):
        run_sql(
            connection,
            f"CREATE DATABASE {identifier(database)} OWNER {identifier(owner)};",
        )


def _database_privileges(connection: Connection, database: str, roles: list[str]) -> None:
    quoted = identifier(database)
    sql = [f"REVOKE ALL ON DATABASE {quoted} FROM PUBLIC;"]
    sql += [f"GRANT CONNECT ON DATABASE {quoted} TO {identifier(role)};" for role in roles]
    run_sql(connection, "\n".join(sql))


def _app_schema(connection: Connection, database: ComponentDatabase, migrator: str) -> None:
    app, mig = identifier(database.app_role), identifier(migrator)
    sql = f"""
REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA IF NOT EXISTS {APP_SCHEMA} AUTHORIZATION {mig};
GRANT USAGE ON SCHEMA {APP_SCHEMA} TO {app};
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {APP_SCHEMA} TO {app};
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {APP_SCHEMA} TO {app};
ALTER DEFAULT PRIVILEGES FOR ROLE {mig} IN SCHEMA {APP_SCHEMA}
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {app};
ALTER DEFAULT PRIVILEGES FOR ROLE {mig} IN SCHEMA {APP_SCHEMA}
  GRANT USAGE, SELECT ON SEQUENCES TO {app};
ALTER ROLE {app} IN DATABASE {identifier(database.database)} SET search_path = {APP_SCHEMA};
ALTER ROLE {mig} IN DATABASE {identifier(database.database)} SET search_path = {APP_SCHEMA};
"""
    run_sql(connection, sql, database.database)


def create_component_database(connection: Connection, database: ComponentDatabase) -> None:
    """Role, baza, prawa połączenia i schemat `app`; ponowne wywołanie niczego nie psuje."""
    roles = [database.app_role] + ([database.migrator_role] if database.migrator_role else [])
    for role in roles:
        _create_role(connection, role)
    _create_database(connection, database.database, database.migrator_role or database.app_role)
    _database_privileges(connection, database.database, roles)
    if database.migrator_role:
        _app_schema(connection, database, database.migrator_role)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
