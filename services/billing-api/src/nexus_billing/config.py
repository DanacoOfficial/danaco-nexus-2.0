# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/config.py
# Responsibility:   Implements config.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia `DANACO_NEXUS_2_BILLING_*` i odczyt sekretów z `$CREDENTIALS_DIRECTORY`."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.engine import URL

ENVIRONMENTS = ("production", "test", "staging")
COMPONENT = "billing"
AUDIENCE = "nexus-billing"
DEFAULT_SECRETS = ("service-key.pem",)
PREFIX = "DANACO_NEXUS_2_BILLING_"


class ConfigError(ValueError):
    """Brak albo niepoprawna wartość ustawienia; komunikat nie zawiera wartości sekretów."""


@dataclass(frozen=True)
class Settings:
    environment: str
    version: str
    database_url: URL
    issuer: str
    jwks_url: str
    secrets_directory: Path | None
    required_secrets: tuple[str, ...]
    migrations_directory: Path
    catalog_directory: Path = Path("services/billing-api/config/catalog")

    @classmethod
    def from_environment(cls, env: Mapping[str, str] | None = None) -> Settings:
        source = os.environ if env is None else env
        return cls(
            environment=_environment(source),
            version=source.get(PREFIX + "VERSION", "0.0.0"),
            database_url=database_url(source),
            issuer=_required(source, "OIDC_ISSUER"),
            jwks_url=_required(source, "JWKS_URL"),
            secrets_directory=_secrets_directory(source),
            required_secrets=_names(source.get(PREFIX + "REQUIRED_SECRETS"), DEFAULT_SECRETS),
            migrations_directory=Path(source.get(PREFIX + "MIGRATIONS_DIRECTORY", "migrations")),
            catalog_directory=Path(source.get(PREFIX + "CATALOG_DIRECTORY", "services/billing-api/config/catalog")),
        )

    def secret_path(self, name: str) -> Path | None:
        if self.secrets_directory is None:
            return None
        return self.secrets_directory / name


def _required(source: Mapping[str, str], name: str) -> str:
    value = source.get(PREFIX + name)
    if not value:
        raise ConfigError(f"Brak ustawienia {PREFIX}{name}.")
    return value


def _environment(source: Mapping[str, str]) -> str:
    value = _required(source, "ENVIRONMENT")
    if value not in ENVIRONMENTS:
        raise ConfigError(f"{PREFIX}ENVIRONMENT musi być jednym z: {', '.join(ENVIRONMENTS)}.")
    return value


def database_url(source: Mapping[str, str]) -> URL:
    """Funkcja buduje połączenie przez gniazdo uniksowe i zmienne libpq (`PGHOST`, `PGPORT`,
    `PGDATABASE`, `PGUSER`)."""
    host = source.get("PGHOST")
    database = source.get("PGDATABASE")
    user = source.get("PGUSER")
    if not (host and database and user):
        raise ConfigError("Brak PGHOST, PGDATABASE albo PGUSER.")
    return URL.create(
        "postgresql+asyncpg",
        username=user,
        database=database,
        port=int(source.get("PGPORT", "5432")),
        query={"host": host},
    )


def _secrets_directory(source: Mapping[str, str]) -> Path | None:
    value = source.get("CREDENTIALS_DIRECTORY")
    return Path(value) if value else None


def _names(value: str | None, default: tuple[str, ...]) -> tuple[str, ...]:
    if value is None:
        return default
    return tuple(name for name in value.split(",") if name)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
