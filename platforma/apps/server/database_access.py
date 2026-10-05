"""Pliki `pg_hba.conf` i `pg_ident.conf` klastra renderowane z rejestru składników.

Reguła: baza składnika przyjmuje tylko własną rolę aplikacji i rolę migracji, logowanie `peer`
przez mapę konto → rola. Pozostałe pary nie mają wpisu, więc PostgreSQL odpowiada
`no pg_hba.conf entry`.
"""

from __future__ import annotations

from typing import Any

from .database_clusters import (
    MONOLITH_DATABASES,
    MONOLITH_MAP,
    Cluster,
    ComponentDatabase,
    cluster_account,
    cluster_databases,
)

HEADER = (
    "# Plik z apps/server/database_access.py (rejestr apps/services/components.json). Nie edytować ręcznie.\n"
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
    if cluster.name == "przedsionki":
        lines.append("# Bazy przedsionka obecnego systemu, przeniesione bez zmiany nazw.")
        for database in MONOLITH_DATABASES:
            method = f"peer map={MONOLITH_MAP}" if database.account else "scram-sha-256"
            lines.append(f"local   {database.database}  {database.role}  {method}")
    lines.append("# Składniki: para baza-rola z rejestru.")
    for database in cluster_databases(registry, cluster):
        for role in _database_roles(database):
            lines.append(f"local   {database.database}  {role}  peer map={database.account}")
    return "\n".join(lines) + "\n"


def render_pg_ident(registry: list[dict[str, Any]], cluster: Cluster) -> str:
    lines = [HEADER, "# MAPA  KONTO SYSTEMU  ROLA"]
    if cluster.name == "przedsionki":
        for database in MONOLITH_DATABASES:
            if database.account:
                lines.append(f"{MONOLITH_MAP}  {database.account}  {database.role}")
    entries: dict[str, list[str]] = {}
    for database in cluster_databases(registry, cluster):
        roles = entries.setdefault(database.account, [])
        roles += [role for role in _database_roles(database) if role not in roles]
    for account, roles in entries.items():
        lines += [f"{account}  {account}  {role}" for role in roles]
    return "\n".join(lines) + "\n"
