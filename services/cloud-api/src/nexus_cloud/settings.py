# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/settings.py
# Responsibility:   Implements settings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia usługi ze zmiennych środowiska, walidowane przy starcie.

Sekrety nie trafiają do zmiennych wprost: zmienna `*_FILE` wskazuje plik, a ścieżka względna
jest liczona od `$CREDENTIALS_DIRECTORY` (systemd `LoadCredential`).
"""

import base64
import binascii
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path

from nexus_events import config as bus_config
from nexus_events.config import EventBusSettings

from nexus_cloud import ports

CREDENTIALS_DIRECTORY = "CREDENTIALS_DIRECTORY"
ISSUER = "DANACO_NEXUS_2_ISSUER"
JWKS_URL = "DANACO_NEXUS_2_JWKS_URL"
DATABASE_URL_FILE = "DANACO_NEXUS_2_CLOUD_DATABASE_URL_FILE"
NEXTCLOUD_URL = "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_URL"
NEXTCLOUD_PUBLIC_URL = "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_PUBLIC_URL"
NEXTCLOUD_ADMIN_USER = "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_ADMIN_USER"
NEXTCLOUD_ADMIN_PASSWORD_FILE = "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_ADMIN_PASSWORD_FILE"  # noqa: S105
ACCOUNT_KEY_FILE = "DANACO_NEXUS_2_CLOUD_ACCOUNT_KEY_FILE"
CONTENT_URL_KEY_FILE = "DANACO_NEXUS_2_CLOUD_CONTENT_URL_KEY_FILE"
INTERNAL_URL = "DANACO_NEXUS_2_CLOUD_INTERNAL_URL"
WEBHOOK_SECRET_FILE = "DANACO_NEXUS_2_CLOUD_WEBHOOK_SECRET_FILE"  # noqa: S105 - nazwa zmiennej
#: Klucz szyfrowania haseł kont Nextcloud (AES-256-GCM) ma tyle bajtów.
ACCOUNT_KEY_BYTES = 32
CLAMD_SOCKET = "DANACO_NEXUS_2_CLOUD_CLAMD_SOCKET"
API_PORT = "DANACO_NEXUS_2_CLOUD_API_PORT"
INTERNAL_PORT = "DANACO_NEXUS_2_CLOUD_INTERNAL_PORT"
PROBE_USER = "DANACO_NEXUS_2_CLOUD_PROBE_USER"
PROBE_PASSWORD_FILE = "DANACO_NEXUS_2_CLOUD_PROBE_PASSWORD_FILE"  # noqa: S105 - nazwa zmiennej
VERSION = "DANACO_NEXUS_2_CLOUD_VERSION"
LISTEN_HOST = "127.0.0.1"
PACKAGE_NAME = "nexus-cloud-api"
REQUIRED = (
    bus_config.ENVIRONMENT_VARIABLE,
    bus_config.SOCKET_VARIABLE,
    ISSUER,
    DATABASE_URL_FILE,
    NEXTCLOUD_URL,
    NEXTCLOUD_ADMIN_USER,
    NEXTCLOUD_ADMIN_PASSWORD_FILE,
    ACCOUNT_KEY_FILE,
    CLAMD_SOCKET,
)


class SettingsError(ValueError):
    """Niepoprawna konfiguracja; komunikat wymienia nazwy zmiennych, nigdy ich wartości."""


@dataclass(frozen=True)
class ProbeAccount:
    user: str
    password: str


@dataclass(frozen=True)
class NextcloudAdmin:
    """Klasa przechowuje konto administracyjne Nextclouda do zakładania kont użytkowników."""

    user: str
    password: str


@dataclass(frozen=True)
class Settings:
    environment: str
    version: str
    api_port: int
    internal_port: int
    database_url: str
    issuer: str
    jwks_url: str
    nextcloud_url: str
    nextcloud_public_url: str
    clamd_socket: str
    event_bus: EventBusSettings
    nextcloud_admin: NextcloudAdmin
    account_key: bytes = field(repr=False)
    probe_account: ProbeAccount | None = None
    webhook_secret: str | None = field(default=None, repr=False)
    content_url_key: bytes | None = field(default=None, repr=False)
    internal_url: str = ""

    @classmethod
    def from_environment(cls, environ: Mapping[str, str] | None = None) -> "Settings":
        environ = os.environ if environ is None else environ
        problems = [f"brak zmiennej {name}" for name in REQUIRED if not environ.get(name)]
        if problems:
            raise SettingsError("; ".join(problems))
        try:
            return _build(environ)
        except (OSError, ValueError) as error:
            raise SettingsError(_describe(error)) from error


def read_secret(environ: Mapping[str, str], variable: str) -> str:
    """Treść pliku wskazanego zmienną; `OSError` niesie nazwę zmiennej, nie ścieżkę."""
    path = Path(environ[variable])
    if not path.is_absolute():
        path = Path(environ.get(CREDENTIALS_DIRECTORY, "")) / path
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError as error:
        raise OSError(f"plik wskazany zmienną {variable} jest nieczytelny") from error


def _describe(error: Exception) -> str:
    if isinstance(error, OSError):
        return str(error)
    return f"niepoprawna wartość: {error}"


def _port(environ: Mapping[str, str], variable: str, default: int) -> int:
    raw = environ.get(variable)
    if raw is None:
        return default
    if not raw.isdigit() or not 1024 <= int(raw) <= 65535:
        raise ValueError(f"{variable} musi być portem 1024-65535")
    return int(raw)


def _event_bus(environ: Mapping[str, str]) -> EventBusSettings:
    password_variable = bus_config.PASSWORD_FILE_VARIABLE
    return EventBusSettings(
        environment=environ[bus_config.ENVIRONMENT_VARIABLE],
        valkey_socket=environ[bus_config.SOCKET_VARIABLE],
        valkey_username=environ.get(bus_config.USERNAME_VARIABLE),
        valkey_password=read_secret(environ, password_variable)
        if environ.get(password_variable)
        else None,
    )


def _probe_account(environ: Mapping[str, str]) -> ProbeAccount | None:
    if not environ.get(PROBE_USER):
        return None
    if not environ.get(PROBE_PASSWORD_FILE):
        raise ValueError(f"{PROBE_USER} wymaga {PROBE_PASSWORD_FILE}")
    return ProbeAccount(environ[PROBE_USER], read_secret(environ, PROBE_PASSWORD_FILE))


def _account_key(environ: Mapping[str, str]) -> bytes:
    """Funkcja czyta klucz szyfrowania haseł kont: 32 bajty zapisane w base64."""
    try:
        key = base64.b64decode(read_secret(environ, ACCOUNT_KEY_FILE), validate=True)
    except binascii.Error as error:
        raise ValueError(f"{ACCOUNT_KEY_FILE} musi wskazywać klucz w base64") from error
    if len(key) != ACCOUNT_KEY_BYTES:
        raise ValueError(f"{ACCOUNT_KEY_FILE} musi wskazywać klucz {ACCOUNT_KEY_BYTES} bajtów")
    return key


def _version(environ: Mapping[str, str]) -> str:
    return environ.get(VERSION) or metadata.version(PACKAGE_NAME)


def _build(environ: Mapping[str, str]) -> Settings:
    issuer = environ[ISSUER].rstrip("/")
    return Settings(
        environment=environ[bus_config.ENVIRONMENT_VARIABLE],
        version=_version(environ),
        api_port=_port(environ, API_PORT, ports.API_PORT),
        internal_port=_port(environ, INTERNAL_PORT, ports.INTERNAL_PORT),
        database_url=read_secret(environ, DATABASE_URL_FILE),
        issuer=issuer,
        jwks_url=environ.get(JWKS_URL) or f"{issuer}/.well-known/jwks.json",
        nextcloud_url=environ[NEXTCLOUD_URL].rstrip("/"),
        nextcloud_public_url=(environ.get(NEXTCLOUD_PUBLIC_URL) or environ[NEXTCLOUD_URL]).rstrip(
            "/"
        ),
        clamd_socket=environ[CLAMD_SOCKET],
        event_bus=_event_bus(environ),
        nextcloud_admin=NextcloudAdmin(
            environ[NEXTCLOUD_ADMIN_USER], read_secret(environ, NEXTCLOUD_ADMIN_PASSWORD_FILE)
        ),
        account_key=_account_key(environ),
        webhook_secret=read_secret(environ, WEBHOOK_SECRET_FILE)
        if environ.get(WEBHOOK_SECRET_FILE)
        else None,
        content_url_key=read_secret(environ, CONTENT_URL_KEY_FILE).encode()
        if environ.get(CONTENT_URL_KEY_FILE)
        else None,
        internal_url=(
            environ.get(INTERNAL_URL)
            or f"http://{LISTEN_HOST}:{_port(environ, INTERNAL_PORT, ports.INTERNAL_PORT)}"
        ).rstrip("/"),
        probe_account=_probe_account(environ),
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
