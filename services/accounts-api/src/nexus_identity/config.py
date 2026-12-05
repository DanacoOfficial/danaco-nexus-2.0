# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/src/nexus_identity/config.py
# Responsibility:   Implements config.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia procesu: zmienne `DANACO_NEXUS_2_IDENTITY_*` i sekrety z katalogu systemd."""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import StrEnum
from importlib.metadata import version
from pathlib import Path

BIND_HOST = "127.0.0.1"
ENVIRONMENTS = ("production", "test", "staging")
PREFIX = "DANACO_NEXUS_2_IDENTITY"
MIN_PORT = 1024
MAX_PORT = 65535


class Role(StrEnum):
    API = "api"
    WORKER = "worker"


class SettingsError(ValueError):
    """Wyjątek oznacza brak albo błędną wartość ustawienia wymaganego przez proces."""


def read_secret(name: str, file_name: str) -> str | None:
    """Funkcja czyta sekret ze zmiennej środowiska, a w jej braku z pliku w
    `CREDENTIALS_DIRECTORY`."""
    direct = os.environ.get(name)
    if direct:
        return direct
    directory = os.environ.get("CREDENTIALS_DIRECTORY")
    if not directory:
        return None
    path = Path(directory) / file_name
    return path.read_text(encoding="utf-8").strip() if path.is_file() else None


def required_variable(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise SettingsError(f"Brak zmiennej środowiska {name}.")
    return value


def _port(name: str) -> int:
    raw = required_variable(name)
    if not raw.isdigit() or not MIN_PORT <= int(raw) <= MAX_PORT:
        raise SettingsError(f"{name} musi być numerem portu {MIN_PORT}-{MAX_PORT}.")
    return int(raw)


@dataclass(frozen=True)
class Settings:
    role: Role
    environment: str
    http_port: int | None
    internal_port: int | None
    database_conninfo: str
    valkey_url: str
    valkey_password: str | None
    log_level: str
    health_refresh_seconds: float
    version: str

    @classmethod
    def from_environment(cls, role: Role) -> Settings:
        environment = required_variable(f"{PREFIX}_ENVIRONMENT")
        if environment not in ENVIRONMENTS:
            raise SettingsError(f"{PREFIX}_ENVIRONMENT spoza {', '.join(ENVIRONMENTS)}.")
        serves_http = role is Role.API
        return cls(
            role=role,
            environment=environment,
            http_port=_port(f"{PREFIX}_HTTP_PORT") if serves_http else None,
            internal_port=_port(f"{PREFIX}_INTERNAL_PORT") if serves_http else None,
            database_conninfo=os.environ.get(f"{PREFIX}_DATABASE_CONNINFO", ""),
            valkey_url=required_variable(f"{PREFIX}_VALKEY_URL"),
            valkey_password=read_secret(f"{PREFIX}_VALKEY_PASSWORD", "valkey-password"),
            log_level=os.environ.get(f"{PREFIX}_LOG_LEVEL", "INFO").upper(),
            health_refresh_seconds=float(os.environ.get(f"{PREFIX}_HEALTH_REFRESH_SECONDS", "10")),
            version=version("accounts-api"),
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
