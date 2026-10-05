"""Przeniesienie baz przedsionka obecnego systemu do klastra przedsionków.

Bazy `nexus_przedsionek` i `nextcloud_test` zostają pod tymi samymi nazwami, z tymi samymi rolami.
Źródło jest tylko czytane (`pg_dump`); w celu powstaje rola (z hashem hasła ze źródła, jeśli je ma),
baza i dane. Cel niepusty albo istniejący z obiektami przerywa przeniesienie. Po odtworzeniu liczby
wierszy każdej tabeli porównuje się ze źródłem.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field

from .database_clusters import MONOLITH_DATABASES, MonolithDatabase
from .database_psql import COMMAND_TIMEOUT_S, Connection, run_sql
from .database_sql import (
    ROLE_ATTRIBUTES,
    database_exists,
    identifier,
    query_by_name,
    role_exists,
)
from .errors import BladInstalacji

TABLES_QUERY = (
    "SELECT quote_ident(schemaname) || '.' || quote_ident(tablename) FROM pg_tables "
    "WHERE schemaname NOT IN ('pg_catalog', 'information_schema') ORDER BY 1"
)
TRANSFER_TIMEOUT_S = 3600


class TransferError(BladInstalacji):
    """Cel przeniesienia nie nadaje się do odtworzenia albo dane po odtworzeniu się różnią."""


@dataclass
class Report:
    database: str
    steps: list[str] = field(default_factory=list)
    tables: dict[str, int] = field(default_factory=dict)


def _password_hash(source: Connection, role: str) -> str | None:
    if not role_exists(source, role):
        raise TransferError(f"źródło nie ma roli {role}")
    result = query_by_name(
        source, "SELECT rolpassword FROM pg_authid WHERE rolname = '{name}'", role
    )
    return result[0] if result else None


def _create_target_role(source: Connection, target: Connection, role: str) -> str:
    identifier(role)
    if role_exists(target, role):
        return f"rola {role} już istnieje w celu"
    password = _password_hash(source, role)
    sql = f"CREATE ROLE {identifier(role)} {ROLE_ATTRIBUTES}"
    if password:
        if "'" in password:
            raise TransferError(f"niedozwolony znak w skrócie hasła roli {role}")
        sql += f" PASSWORD '{password}'"
    run_sql(target, sql + ";")
    return f"rola {role} założona" + (" ze skrótem hasła ze źródła" if password else "")


def _row_counts(connection: Connection, database: str) -> dict[str, int]:
    return {
        tabela: int(run_sql(connection, "SELECT count(*) FROM " + tabela, database)[0])  # noqa: S608
        for tabela in run_sql(connection, TABLES_QUERY, database)
    }


def _check_target(target: Connection, database: MonolithDatabase) -> bool:
    """Prawda, gdy baza w celu już istnieje (pusta); błąd, gdy ma obiekty."""
    if not database_exists(target, database.database):
        return False
    if _row_counts(target, database.database):
        raise TransferError(
            f"baza {database.database} w celu ma już tabele; przeniesienie przerwane"
        )
    return True


def _program_command(connection: Connection, program: str, *arguments: str) -> list[str]:
    path = connection.programs / "usr/lib/postgresql/18/bin" / program
    libraries = connection.programs / "usr/lib/x86_64-linux-gnu"
    return [
        *connection.prefix,
        "/usr/bin/env",
        f"LD_LIBRARY_PATH={libraries}",
        str(path),
        "-h",
        connection.socket_dir,
        "-p",
        str(connection.port),
        "-U",
        connection.role,
        *arguments,
    ]


def _restore(source: Connection, target: Connection, database: str) -> None:
    dump = subprocess.Popen(  # noqa: S603
        _program_command(source, "pg_dump", "-Fc", "-d", database),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    restore = subprocess.run(  # noqa: S603
        _program_command(target, "pg_restore", "--exit-on-error", "-d", database),
        stdin=dump.stdout,
        capture_output=True,
        text=True,
        check=False,
        timeout=TRANSFER_TIMEOUT_S,
    )
    dump.stdout.close()  # type: ignore[union-attr]
    dump_error = dump.stderr.read().decode(errors="replace").strip()  # type: ignore[union-attr]
    if dump.wait(timeout=COMMAND_TIMEOUT_S) != 0 or restore.returncode != 0:
        raise TransferError(f"{database}: {dump_error or restore.stderr.strip()}")


def plan(source: Connection, target: Connection) -> list[Report]:
    """Co zostałoby zrobione dla każdej bazy; niczego nie zmienia ani w źródle, ani w celu."""
    reports = []
    for database in MONOLITH_DATABASES:
        report = Report(database.database)
        if not database_exists(source, database.database):
            report.steps.append("źródło nie ma tej bazy: pomijam")
        else:
            size = query_by_name(
                source, "SELECT pg_size_pretty(pg_database_size('{name}'))", database.database
            )[0]
            report.steps += [
                f"źródło: {size}",
                f"rola {database.role} w celu",
                "baza i dane w celu",
            ]
            report.tables = _row_counts(source, database.database)
            report.steps.append(f"{len(report.tables)} tabel do porównania liczby wierszy")
        reports.append(report)
    return reports


def transfer(source: Connection, target: Connection) -> list[Report]:
    """Odtwarza bazy w celu i porównuje liczby wierszy; rozbieżność kończy się błędem."""
    reports = []
    for database in MONOLITH_DATABASES:
        report = Report(database.database)
        if not database_exists(source, database.database):
            report.steps.append("źródło nie ma tej bazy: pomijam")
            reports.append(report)
            continue
        exists = _check_target(target, database)
        report.steps.append(_create_target_role(source, target, database.role))
        if not exists:
            run_sql(
                target,
                f"CREATE DATABASE {identifier(database.database)} OWNER {identifier(database.role)};",
            )
        _restore(source, target, database.database)
        report.tables = _row_counts(source, database.database)
        if _row_counts(target, database.database) != report.tables:
            raise TransferError(
                f"baza {database.database}: liczby wierszy w celu różnią się od źródła"
            )
        report.steps.append(f"odtworzono, {len(report.tables)} tabel zgodnych")
        reports.append(report)
    return reports
