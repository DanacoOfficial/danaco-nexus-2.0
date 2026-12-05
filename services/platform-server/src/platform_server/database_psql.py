# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/database_psql.py
# Responsibility:   Implements database_psql.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wywołania `psql` na klastrze przez gniazdo uniksowe; SQL idzie standardowym wejściem."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .errors import BladInstalacji

POSTGRESQL_PROGRAMS = Path(os.environ.get("DANACO_NEXUS_2_POSTGRESQL_DIR", "postgresql"))
COMMAND_TIMEOUT_S = 120


class PsqlError(BladInstalacji):
    """`psql` zakończył się błędem; komunikat zawiera wyjście błędów bez SQL-a."""


@dataclass(frozen=True)
class Connection:
    """Klasa przechowuje adres klastra, rolę logowania i opcjonalny przedrostek polecenia (na
    przykład `sudo -n -u
    konto`)."""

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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
