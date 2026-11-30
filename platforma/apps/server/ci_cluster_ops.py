# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Operacje na klastrze testowym CI: inicjalizacja danych, rola `nexus_ci`, sprzątanie, kontrola."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .ci_cluster import (
    CI_PORT,
    CI_ROLE,
    CONFIG_DIR,
    SOCKET_DIR,
    config_files,
    render_role_sql,
    runner_accounts,
)
from .database_psql import POSTGRESQL_PROGRAMS, Connection, run_sql
from .errors import BladInstalacji
from .system_settings import WLASCICIEL_CI

INITDB = POSTGRESQL_PROGRAMS / "usr/lib/postgresql/18/bin/initdb"
LIBRARIES = POSTGRESQL_PROGRAMS / "usr/lib/x86_64-linux-gnu"
INITDB_TIMEOUT_S = 300


def admin_connection(use_sudo: bool = True) -> Connection:
    """Połączenie konta klastra (peer); poza kontem klastra przez `sudo -n -u`."""
    prefix = ("sudo", "-n", "-u", WLASCICIEL_CI) if use_sudo else ()
    return Connection(SOCKET_DIR, CI_PORT, WLASCICIEL_CI, prefix)


def initialize_data(data_dir: Path, as_account: tuple[str, ...] = ()) -> bool:
    """Zakłada klaster, jeśli katalog danych jest pusty; zwraca, czy coś zrobiono."""
    if (data_dir / "PG_VERSION").is_file():
        return False
    if data_dir.exists() and any(data_dir.iterdir()):
        raise BladInstalacji(f"{data_dir} nie jest pusty i nie zawiera klastra PostgreSQL")
    command = [
        *as_account,
        "/usr/bin/env",
        f"LD_LIBRARY_PATH={LIBRARIES}",
        str(INITDB),
        "-D",
        str(data_dir),
        "-U",
        WLASCICIEL_CI,
        "-A",
        "peer",
        "-E",
        "UTF8",
        "--no-instructions",
    ]
    result = subprocess.run(  # noqa: S603
        command, capture_output=True, text=True, check=False, timeout=INITDB_TIMEOUT_S
    )
    if result.returncode != 0:
        raise BladInstalacji(f"initdb: {result.stderr.strip()}")
    return True


def write_config(config_dir: Path = CONFIG_DIR, group: str = WLASCICIEL_CI) -> list[Path]:
    """Zapisuje pliki konfiguracji klastra (root:grupa konta klastra, 0640); zwraca zmienione."""
    config_dir.mkdir(parents=True, exist_ok=True)
    changed = []
    for name, text in config_files().items():
        target = config_dir / name
        if target.is_file() and target.read_text(encoding="utf-8") == text:
            continue
        temporary = target.with_name(f".{name}.tmp")
        temporary.write_text(text, encoding="utf-8")
        os.chmod(temporary, 0o640)
        os.replace(temporary, target)
        shutil.chown(target, user=0, group=group)
        changed.append(target)
    return changed


def ensure_role(connection: Connection) -> None:
    run_sql(connection, render_role_sql())


def config_differences(config_dir: Path = CONFIG_DIR) -> list[str]:
    """Pliki konfiguracji, których brak albo treść różni się od wyrenderowanej."""
    differences = []
    for name, text in config_files().items():
        target = config_dir / name
        if not target.is_file() or target.read_text(encoding="utf-8") != text:
            differences.append(f"{target} różni się od wyrenderowanego")
    return differences


def check(connection: Connection) -> list[str]:
    """Lista problemów roli `nexus_ci` i kont logujących; pusta oznacza zgodność z architekturą 5.8."""
    rows = run_sql(
        connection,
        "SELECT rolname, rolsuper, rolcreatedb, rolcreaterole, rolreplication "
        "FROM pg_roles WHERE rolcanlogin ORDER BY rolname",
    )
    roles = {row.split("|")[0]: row.split("|")[1:] for row in rows}
    problems = []
    if roles.get(CI_ROLE) != ["f", "t", "f", "f"]:
        problems.append(f"rola {CI_ROLE}: oczekiwano super=f, createdb=t, createrole=f, repl=f")
    problems += [
        f"nieoczekiwana rola z prawem logowania: {name}"
        for name in sorted(set(roles) - {CI_ROLE, WLASCICIEL_CI})
    ]
    if not runner_accounts():
        problems.append("brak kont runnerów w opisie kont potoku")
    return problems
