# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/platform/sandbox_cluster.py
# Responsibility:   Implements sandbox_cluster.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Prawdziwy klaster PostgreSQL 18 na gnieździe w katalogu tymczasowym, do testów integracyjnych.

Klaster używa wyrenderowanych plików `pg_hba.conf` i `pg_ident.conf`, w których konta systemowe
składników zastąpiono kontem uruchamiającym test (metoda `peer` nie pozwala logować się innym).
"""

from __future__ import annotations

import copy
import getpass
import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from platform_server.database_access import render_pg_hba, render_pg_ident
from platform_server.database_clusters import (
    SHARED_SERVICES_COMPONENT,
    Cluster,
    cluster_account,
)
from platform_server.database_psql import POSTGRESQL_PROGRAMS, Connection
from platform_server.registry import wczytaj_rejestr

BIN = POSTGRESQL_PROGRAMS / "usr/lib/postgresql/18/bin"
LIBRARIES = POSTGRESQL_PROGRAMS / "usr/lib/x86_64-linux-gnu"
AVAILABLE = (BIN / "initdb").is_file()
SANDBOX_PORT = 54399


def _run_command(*arguments: str) -> None:
    environment = {**os.environ, "LD_LIBRARY_PATH": str(LIBRARIES)}
    subprocess.run(arguments, check=True, capture_output=True, env=environment, timeout=120)


def hba_for_account(text: str, admin_account: str, user_name: str) -> str:
    """Wiersz administratora i drugą kolumnę `pg_ident` zamienia na konto uruchamiające test."""
    result = []
    for wiersz in text.splitlines():
        fields = wiersz.split()
        if wiersz.startswith("local   all  "):
            wiersz = wiersz.replace(admin_account, user_name)
        elif len(fields) == 3 and not wiersz.startswith(("#", "local")):
            wiersz = f"{fields[0]}  {user_name}  {fields[2]}"
        result.append(wiersz)
    return "\n".join(result) + "\n"


def sandbox_registry(cluster: Cluster) -> list[dict[str, Any]]:
    """Rejestr, w którym konto klastra to konto uruchamiające test (jedyny superużytkownik)."""
    registry = copy.deepcopy(wczytaj_rejestr())
    component = next(s for s in registry if s["id"] == SHARED_SERVICES_COMPONENT)
    component["srodowiska"][cluster.account_environment]["konto"] = getpass.getuser()
    return registry


@contextmanager
def sandbox_cluster(cluster: Cluster, port: int = SANDBOX_PORT) -> Iterator[Connection]:
    """Uruchamia klaster i zwraca połączenie administratora; po teście zatrzymuje i usuwa dane."""
    registry = sandbox_registry(cluster)
    user_name = getpass.getuser()
    root = Path(tempfile.mkdtemp(prefix="pg-probny-"))
    data_dir, socket_dirs = root / "dane", root / "gniazda"
    socket_dirs.mkdir()
    try:
        _run_command(
            str(BIN / "initdb"), "-D", str(data_dir), "-U", user_name, "-A", "peer", "-E", "UTF8"
        )
        admin = cluster_account(registry, cluster)
        (root / "pg_hba.conf").write_text(
            hba_for_account(render_pg_hba(registry, cluster), admin, user_name), encoding="utf-8"
        )
        (root / "pg_ident.conf").write_text(
            hba_for_account(render_pg_ident(registry, cluster), admin, user_name), encoding="utf-8"
        )
        options = (
            f"-c port={port} -c listen_addresses= -c unix_socket_directories={socket_dirs} "
            f"-c hba_file={root / 'pg_hba.conf'} -c ident_file={root / 'pg_ident.conf'}"
        )
        _run_command(
            str(BIN / "pg_ctl"),
            "-D",
            str(data_dir),
            "-o",
            options,
            "-w",
            "-l",
            str(root / "log"),
            "start",
        )
        try:
            yield Connection(str(socket_dirs), port, user_name)
        finally:
            _run_command(str(BIN / "pg_ctl"), "-D", str(data_dir), "-m", "immediate", "stop")
    finally:
        shutil.rmtree(root, ignore_errors=True)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
