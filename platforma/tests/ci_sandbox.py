# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Klaster próbny z plikami konfiguracji klastra CI; konto systemowe zastąpiono kontem testu."""

from __future__ import annotations

import getpass
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sandbox_cluster import BIN, _run_command
from server.ci_cluster import CI_ROLE, IDENT_MAP, render_pg_hba
from server.database_psql import Connection
from server.system_settings import WLASCICIEL_CI

SANDBOX_PORT = 54397


@contextmanager
def ci_sandbox(port: int = SANDBOX_PORT) -> Iterator[tuple[Connection, Path]]:
    """Zwraca połączenie administratora i katalog danych; po teście zatrzymuje i usuwa klaster."""
    user_name = getpass.getuser()
    root = Path(tempfile.mkdtemp(prefix="pg-ci-probny-"))
    data_dir, sockets = root / "dane", root / "gniazda"
    sockets.mkdir()
    try:
        _run_command(
            str(BIN / "initdb"), "-D", str(data_dir), "-U", user_name, "-A", "peer", "-E", "UTF8"
        )
        (root / "pg_hba.conf").write_text(
            render_pg_hba().replace(WLASCICIEL_CI, user_name), encoding="utf-8"
        )
        (root / "pg_ident.conf").write_text(
            f"{IDENT_MAP}  {user_name}  {CI_ROLE}\n", encoding="utf-8"
        )
        options = (
            f"-c port={port} -c listen_addresses= -c unix_socket_directories={sockets} "
            f"-c hba_file={root / 'pg_hba.conf'} -c ident_file={root / 'pg_ident.conf'} "
            "-c fsync=off -c synchronous_commit=off -c full_page_writes=off"
        )
        _run_command(
            str(BIN / "pg_ctl"), "-D", str(data_dir), "-o", options, "-w",
            "-l", str(root / "log"), "start",
        )  # fmt: skip
        try:
            yield Connection(str(sockets), port, user_name), data_dir
        finally:
            _run_command(str(BIN / "pg_ctl"), "-D", str(data_dir), "-m", "immediate", "stop")
    finally:
        shutil.rmtree(root, ignore_errors=True)
