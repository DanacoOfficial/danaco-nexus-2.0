"""Wywołania `psql` na klastrze przez gniazdo uniksowe; SQL idzie standardowym wejściem."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from .errors import BladInstalacji

POSTGRESQL_PROGRAMS = Path("/danaco-nexus/danaco-services/postgresql")
COMMAND_TIMEOUT_S = 120


class PsqlError(BladInstalacji):
    """`psql` zakończył się błędem; komunikat zawiera wyjście błędów bez SQL-a."""


@dataclass(frozen=True)
class Connection:
    """Adres klastra, rola logowania i opcjonalny przedrostek polecenia (np. `sudo -n -u konto`)."""

    socket_dir: str
    port: int
    role: str
    prefix: tuple[str, ...] = ()
    programs: Path = POSTGRESQL_PROGRAMS


def _arguments(connection: Connection, database: str) -> list[str]:
    psql = connection.programs / "usr/lib/postgresql/18/bin/psql"
    return [
        *connection.prefix,
        "/usr/bin/env",
        f"LD_LIBRARY_PATH={connection.programs / 'usr/lib/x86_64-linux-gnu'}",
        str(psql),
        "-X",
        "-q",
        "-A",
        "-t",
        "-v",
        "ON_ERROR_STOP=1",
        "-h",
        connection.socket_dir,
        "-p",
        str(connection.port),
        "-U",
        connection.role,
        "-d",
        database,
        "-f",
        "-",
    ]


def run_sql(connection: Connection, sql: str, database: str = "postgres") -> list[str]:
    """Wykonuje SQL i zwraca niepuste wiersze wyniku; błąd kończy się `BladPsql`."""
    result = subprocess.run(  # noqa: S603
        _arguments(connection, database),
        input=sql,
        capture_output=True,
        text=True,
        check=False,
        timeout=COMMAND_TIMEOUT_S,
    )
    if result.returncode != 0:
        raise PsqlError(f"psql ({database}): {result.stderr.strip()}")
    return [wiersz for wiersz in result.stdout.splitlines() if wiersz]
