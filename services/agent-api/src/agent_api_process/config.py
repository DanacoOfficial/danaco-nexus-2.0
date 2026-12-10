# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/agent-api/src/agent_api_process/config.py
# Responsibility:   Implements config.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Ustawienia procesu HTTP ze zmiennych środowiska, walidowane przy starcie.

Ustawienia modułu agent (baza, katalogi, sandbox) czyta `nexus_agent.config.Settings`; tu są
wyłącznie wartości samego procesu HTTP: wystawca tokenów, JWKS, porty API i metryk oraz wersja.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from importlib import metadata

ISSUER = "DANACO_NEXUS_2_ISSUER"
JWKS_URL = "DANACO_NEXUS_2_JWKS_URL"
API_PORT = "DANACO_NEXUS_2_AGENT_API_PORT"
METRICS_PORT = "DANACO_NEXUS_2_AGENT_METRICS_PORT"
VERSION = "DANACO_NEXUS_2_AGENT_VERSION"
COMMIT = "DANACO_NEXUS_2_AGENT_COMMIT"
ENVIRONMENT = "DANACO_NEXUS_2_ENVIRONMENT"
#: Port HTTP procesu na produkcji (`docs/architecture/agent-nexus.md`, rozdział 0.1).
DEFAULT_API_PORT = 9370
#: Port metryk API na produkcji (`docs/architecture/agent-nexus.md`, rozdział 14, wiersz 3).
DEFAULT_METRICS_PORT = 9371
LISTEN_HOST = "127.0.0.1"
PACKAGE_NAME = "agent-api-process"
MIN_PORT = 1024
MAX_PORT = 65535


class SettingsError(ValueError):
    """Niepoprawna konfiguracja; komunikat wymienia nazwy zmiennych, nigdy ich wartości."""


@dataclass(frozen=True)
class HostSettings:
    issuer: str
    jwks_url: str
    api_port: int
    version: str
    metrics_port: int = DEFAULT_METRICS_PORT
    commit: str = ""
    environment: str = ""

    @classmethod
    def from_environment(cls, environ: Mapping[str, str] | None = None) -> "HostSettings":
        environ = os.environ if environ is None else environ
        issuer = environ.get(ISSUER, "").rstrip("/")
        if not issuer:
            raise SettingsError(f"brak zmiennej {ISSUER}")
        api_port = _port(environ.get(API_PORT), API_PORT, DEFAULT_API_PORT)
        metrics_port = _port(environ.get(METRICS_PORT), METRICS_PORT, DEFAULT_METRICS_PORT)
        if metrics_port == api_port:
            raise SettingsError(f"{METRICS_PORT} musi różnić się od {API_PORT}")
        return cls(
            issuer=issuer,
            jwks_url=environ.get(JWKS_URL) or f"{issuer}/.well-known/jwks.json",
            api_port=api_port,
            version=environ.get(VERSION) or _package_version(),
            metrics_port=metrics_port,
            commit=environ.get(COMMIT, ""),
            environment=environ.get(ENVIRONMENT, ""),
        )


def _port(raw: str | None, name: str, default: int) -> int:
    if raw is None or raw == "":
        return default
    if not raw.isdigit() or not MIN_PORT <= int(raw) <= MAX_PORT:
        raise SettingsError(f"{name} musi być portem {MIN_PORT}-{MAX_PORT}")
    return int(raw)


def _package_version() -> str:
    try:
        return metadata.version(PACKAGE_NAME)
    except metadata.PackageNotFoundError:
        return "0.0.0"


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
