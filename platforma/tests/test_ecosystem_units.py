# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostki i konfiguracja usług wspólnych staging: render, spójność wartości, limity, utwardzenie."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from paths import KORZEN, SZABLONY
from services import configs, units
from services.files import czytaj
from services.values import wczytaj_wartosci

SERVER = KORZEN / "apps" / "server"
UNITS_DIR = SZABLONY / "ecosystem-units"
UNIT_VALUES = wczytaj_wartosci(SERVER / "values-units-staging.env")
QDRANT_VALUES = {
    name: wczytaj_wartosci(SERVER / f"values-qdrant-{name}.env")
    for name in ("production", "staging")
}
VALKEY_STAGING = wczytaj_wartosci(SERVER / "values-valkey-staging.env")
# Katalog obecnego systemu; `/etc/danaco/secrets/danaco-nexus-2.0` (sekrety) nim nie jest.
CURRENT_SYSTEM_PATH = re.compile(r"/danaco-nexus/danaco-projects/danaco-nexus-1\.0\b")


def _units() -> dict[str, str]:
    return units.renderuj_katalog(UNITS_DIR, UNIT_VALUES, None)


def _lines(name: str) -> list[str]:
    return _units()[name].splitlines()


def test_units_exist_for_qdrant_and_valkey_staging() -> None:
    assert sorted(_units()) == [
        "danaco-nexus-2-qdrant-staging.service",
        "danaco-nexus-2-valkey-staging.service",
    ]


def test_units_run_as_shared_staging_account() -> None:
    for name in _units():
        lines = _lines(name)
        assert "User=danaco-nexus-platform-test" in lines and "Group=danaco-nexus-platform-test" in lines
        assert "OnFailure=danaco-nexus-2-powiadom@%n.service" in lines
        assert "UMask=0077" in lines and "NoNewPrivileges=true" in lines


def test_units_do_not_use_current_system_directory() -> None:
    for text in _units().values():
        assert not CURRENT_SYSTEM_PATH.search(text)


def test_qdrant_reads_key_from_credential_not_config() -> None:
    lines = _lines("danaco-nexus-2-qdrant-staging.service")
    key_file = UNIT_VALUES["QDRANT_KEY_FILE"]
    assert f"LoadCredential=qdrant-api-key:{key_file}" in lines
    start = next(line for line in lines if line.startswith("ExecStart="))
    assert 'cat "$CREDENTIALS_DIRECTORY/qdrant-api-key"' in start.replace("$$", "$")
    assert f"--config-path {UNIT_VALUES['QDRANT_CONFIG']}" in start
    assert key_file not in start


def test_limits_match_architecture_table_5_4() -> None:
    qdrant = _lines("danaco-nexus-2-qdrant-staging.service")
    valkey = _lines("danaco-nexus-2-valkey-staging.service")
    assert {"MemoryHigh=1G", "MemoryMax=2G", "CPUWeight=512", "MemorySwapMax=0"} <= set(qdrant)
    assert {"MemoryHigh=384M", "MemoryMax=512M", "CPUWeight=64", "MemorySwapMax=0"} <= set(valkey)


def test_write_paths_limited_and_valkey_unix_socket_only() -> None:
    assert f"ReadWritePaths={UNIT_VALUES['QDRANT_DATA']}" in _lines(
        "danaco-nexus-2-qdrant-staging.service"
    )
    valkey = _lines("danaco-nexus-2-valkey-staging.service")
    assert f"ReadWritePaths={UNIT_VALUES['VALKEY_DATA']} {UNIT_VALUES['SOCKET_DIR']}" in valkey
    assert "RestrictAddressFamilies=AF_UNIX" in valkey


def test_units_require_project_and_program_mounts() -> None:
    qdrant = _lines("danaco-nexus-2-qdrant-staging.service")
    valkey = _lines("danaco-nexus-2-valkey-staging.service")
    root = UNIT_VALUES["MOUNT_ROOT"]
    assert f"RequiresMountsFor={root} {UNIT_VALUES['QDRANT_PROGRAM_DIR']}" in qdrant
    assert f"RequiresMountsFor={root} {UNIT_VALUES['VALKEY_PROGRAM_DIR']}" in valkey


def test_unit_values_match_instance_value_files() -> None:
    staging = QDRANT_VALUES["staging"]
    assert UNIT_VALUES["QDRANT_DATA"] == staging["QDRANT_DATA"]
    assert UNIT_VALUES["QDRANT_HTTP_PORT"] == staging["QDRANT_HTTP_PORT"] == "6345"
    assert UNIT_VALUES["VALKEY_DATA"] == VALKEY_STAGING["VALKEY_DANE"]
    assert VALKEY_STAGING["VALKEY_GNIAZDO"] == f"{UNIT_VALUES['SOCKET_DIR']}/valkey.sock"


def test_qdrant_instance_ports_match_architecture() -> None:
    ports = {
        (name, key): values[key]
        for name, values in QDRANT_VALUES.items()
        for key in ("QDRANT_HTTP_PORT", "QDRANT_GRPC_PORT")
    }
    assert ports == {
        ("production", "QDRANT_HTTP_PORT"): "6355",
        ("production", "QDRANT_GRPC_PORT"): "6356",
        ("staging", "QDRANT_HTTP_PORT"): "6345",
        ("staging", "QDRANT_GRPC_PORT"): "6346",
    }


@pytest.mark.parametrize("name", ["production", "staging"])
def test_qdrant_config_has_jwt_rbac_loopback_and_instance_directory(name: str) -> None:
    values = QDRANT_VALUES[name]
    text = configs.renderuj(czytaj(SZABLONY / "qdrant-ecosystem" / "config.yaml.template"), values)
    assert "  jwt_rbac: true\n" in text
    assert "  host: 127.0.0.1\n" in text
    assert f"  http_port: {values['QDRANT_HTTP_PORT']}\n" in text
    assert f"storage_path: {values['QDRANT_DATA']}/storage\n" in text
    assert "api_key" not in text, "klucz administratora nie może leżeć w pliku konfiguracji"
    assert "/danaco/" not in text.replace("/danaco-nexus/danaco-projects/", "")


@pytest.mark.skipif(shutil.which("systemd-analyze") is None, reason="brak systemd-analyze")
def test_systemd_analyze_reports_no_syntax_errors(tmp_path: Path) -> None:
    for name, text in _units().items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    result = subprocess.run(
        [
            "systemd-analyze",
            "verify",
            "--recursive-errors=no",
            *(str(tmp_path / name) for name in _units()),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    lines = [
        line
        for line in result.stderr.splitlines()
        if "Failed to" not in line and "not found" not in line and "No such file" not in line
    ]
    assert not [line for line in lines if "Unknown" in line or "Invalid" in line], lines
