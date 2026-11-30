# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Klaster PostgreSQL testowy CI (port 5435): pg_hba, pg_ident, rola `nexus_ci` i SQL sprzątania.

Testy wydań tworzą bazy rolą `nexus_ci` z prawem `CREATEDB`; prawo to istnieje wyłącznie w tym
klastrze. Dane są jednorazowe, więc bazy starsze niż 6 godzin usuwa timer sprzątania.
"""

from __future__ import annotations

from pathlib import Path

from .accounts import GRUPA_GNIAZD
from .pipeline.pipeline_accounts import wczytaj_opis
from .system_settings import KATALOG_GNIAZD, PODKATALOG_KLASTRA, WLASCICIEL_CI

CI_PORT = 5435
CI_ROLE = "nexus_ci"
IDENT_MAP = "ci-runners"
CLUSTER_HOME = Path("/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/postgres-ci")
DATA_DIR = CLUSTER_HOME / "data"
CONFIG_DIR = CLUSTER_HOME / "config"
SOCKET_DIR = f"{KATALOG_GNIAZD}/{PODKATALOG_KLASTRA['ci']}"
SOCKET_GROUP = GRUPA_GNIAZD["ci"]
ROLE_SQL = """\
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'nexus_ci') THEN
    CREATE ROLE nexus_ci LOGIN CREATEDB NOSUPERUSER NOCREATEROLE NOREPLICATION NOBYPASSRLS;
  END IF;
END
$$;
ALTER ROLE nexus_ci LOGIN CREATEDB NOSUPERUSER NOCREATEROLE NOREPLICATION NOBYPASSRLS;
"""
HEADER = (
    "# Plik z apps/server/ci_cluster.py (krok platforma.E32). Nie edytować ręcznie.\n"
    "# Brak wpisu dla pary baza-rola oznacza odmowę (no pg_hba.conf entry).\n"
)


CLEANUP_SQL = """\
SELECT format('DROP DATABASE %I WITH (FORCE)', datname)
FROM pg_database
WHERE NOT datistemplate AND datname <> 'postgres'
  AND (pg_stat_file('base/' || oid || '/PG_VERSION', true)).modification
      < now() - interval '6 hours'
\\gexec
"""


def runner_accounts() -> tuple[str, ...]:
    """Konta runnerów z opisu kont potoku (`runner: true`); tylko one logują się rolą `nexus_ci`."""
    return tuple(wpis["nazwa"] for wpis in wczytaj_opis()["konta"] if wpis["runner"])


def render_pg_hba() -> str:
    return (
        f"{HEADER}\n# TYPE  DATABASE  USER  METHOD\n"
        "# Administracja: konto klastra (jedyny superużytkownik z prawem logowania).\n"
        f"local   all  {WLASCICIEL_CI}  peer\n"
        "# Runnery: rola testowa przez mapę konto systemowe → rola.\n"
        f"local   all  {CI_ROLE}  peer map={IDENT_MAP}\n"
    )


def render_pg_ident() -> str:
    lines = [HEADER, "# MAPA  KONTO SYSTEMU  ROLA"]
    lines += [f"{IDENT_MAP}  {account}  {CI_ROLE}" for account in runner_accounts()]
    return "\n".join(lines) + "\n"


def render_role_sql() -> str:
    """Zakłada rolę albo przywraca jej atrybuty; wykonanie ponowne nie zmienia stanu."""
    return ROLE_SQL


def render_cleanup_sql() -> str:
    """Usuwa bazy użytkowników starsze niż 6 godzin; wiek to czas utworzenia pliku PG_VERSION bazy.

    `WITH (FORCE)` zamyka sesje porzuconych testów, które inaczej blokowałyby usunięcie.
    """
    return CLEANUP_SQL


def config_files() -> dict[str, str]:
    """Nazwa pliku w katalogu konfiguracji klastra → treść."""
    return {
        "pg_hba.conf": render_pg_hba(),
        "pg_ident.conf": render_pg_ident(),
        "role.sql": render_role_sql(),
        "cleanup.sql": render_cleanup_sql(),
    }
