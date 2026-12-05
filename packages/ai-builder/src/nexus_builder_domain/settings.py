# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_domain/settings.py
# Responsibility:   Implements settings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia procesu: zmienne środowiska i sekrety z katalogu poświadczeń
(`CREDENTIALS_DIRECTORY`)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import StrEnum
from importlib.metadata import version
from pathlib import Path

BIND_HOST = "127.0.0.1"
ENVIRONMENTS = ("production", "test", "staging")


class Role(StrEnum):
    API = "api"
    HOSTING = "hosting"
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
    if not raw.isdigit() or not 1024 <= int(raw) <= 65535:
        raise SettingsError(f"{name} musi być numerem portu 1024-65535.")
    return int(raw)


@dataclass(frozen=True)
class Settings:
    role: Role
    environment: str
    http_port: int | None
    metrics_port: int
    database_url: str | None
    valkey_url: str | None
    jwks_url: str | None
    blob_store_path: Path
    log_level: str
    health_refresh_seconds: float
    version: str

    @classmethod
    def from_environment(cls, role: Role) -> Settings:
        environment = required_variable("DANACO_NEXUS_2_BUILDER_ENVIRONMENT")
        if environment not in ENVIRONMENTS:
            raise SettingsError(f"DANACO_NEXUS_2_BUILDER_ENVIRONMENT spoza {', '.join(ENVIRONMENTS)}.")
        prefix = f"DANACO_NEXUS_2_BUILDER_{role.value.upper()}"
        return cls(
            role=role,
            environment=environment,
            http_port=None if role is Role.WORKER else _port(f"{prefix}_HTTP_PORT"),
            metrics_port=_port(f"{prefix}_METRICS_PORT"),
            database_url=read_secret("DANACO_NEXUS_2_BUILDER_DATABASE_URL", "database-url"),
            valkey_url=read_secret("DANACO_NEXUS_2_BUILDER_VALKEY_URL", "valkey-url"),
            jwks_url=os.environ.get("DANACO_NEXUS_2_BUILDER_JWKS_URL"),
            blob_store_path=Path(required_variable("DANACO_NEXUS_2_BUILDER_BLOB_STORE_PATH")),
            log_level=os.environ.get("DANACO_NEXUS_2_BUILDER_LOG_LEVEL", "INFO").upper(),
            health_refresh_seconds=float(os.environ.get("DANACO_NEXUS_2_BUILDER_HEALTH_REFRESH_SECONDS", "10")),
            version=version("nexus-ai-builder"),
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
