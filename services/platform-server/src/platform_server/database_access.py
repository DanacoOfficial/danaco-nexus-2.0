# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/database_access.py
# Responsibility:   Implements database_access.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pliki `pg_hba.conf` i `pg_ident.conf` klastra renderowane z rejestru składników.

Reguła: baza składnika przyjmuje tylko własną rolę aplikacji i rolę migracji, logowanie `peer`
przez mapę konto — rola. Pozostałe pary nie mają wpisu, więc PostgreSQL odpowiada
`no pg_hba.conf entry`.
"""

from __future__ import annotations

from typing import Any

from .database_clusters import Cluster, ComponentDatabase, cluster_account, cluster_databases

HEADER = (
    "# Plik z platform_server/database_access.py (rejestr components.json). Nie edytować ręcznie.\n"
    "# Brak wpisu dla pary baza-rola oznacza odmowę (no pg_hba.conf entry).\n"
)


def _database_roles(database: ComponentDatabase) -> list[str]:
    return [database.app_role] + ([database.migrator_role] if database.migrator_role else [])


def render_pg_hba(registry: list[dict[str, Any]], cluster: Cluster) -> str:
    lines = [
        HEADER,
        "# TYPE  DATABASE  USER  METHOD",
        "# Administracja: konto klastra (jedyny superużytkownik z prawem logowania).",
        f"local   all  {cluster_account(registry, cluster)}  peer",
    ]
    lines.append("# Składniki: para baza-rola z rejestru.")
    for database in cluster_databases(registry, cluster):
        for role in _database_roles(database):
            lines.append(f"local   {database.database}  {role}  peer map={database.account}")
    return "\n".join(lines) + "\n"


def render_pg_ident(registry: list[dict[str, Any]], cluster: Cluster) -> str:
    lines = [HEADER, "# MAPA  KONTO SYSTEMU  ROLA"]
    entries: dict[str, list[str]] = {}
    for database in cluster_databases(registry, cluster):
        roles = entries.setdefault(database.account, [])
        roles += [role for role in _database_roles(database) if role not in roles]
    for account, roles in entries.items():
        lines += [f"{account}  {account}  {role}" for role in roles]
    return "\n".join(lines) + "\n"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
