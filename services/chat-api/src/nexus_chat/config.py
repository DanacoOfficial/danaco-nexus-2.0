# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/config.py
# Responsibility:   Implements config.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia usługi ze zmiennych środowiska, walidowane przy starcie.

Sekrety nie trafiają do zmiennych wprost: zmienna `*_FILE` wskazuje plik, a ścieżka względna
jest liczona od `$CREDENTIALS_DIRECTORY` (systemd `LoadCredential`).
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

from nexus_events import config as bus_config
from nexus_events.config import EventBusSettings

from nexus_chat import ports

CREDENTIALS_DIRECTORY = "CREDENTIALS_DIRECTORY"
ENVIRONMENT = bus_config.ENVIRONMENT_VARIABLE
ISSUER = "DANACO_NEXUS_2_ISSUER"
JWKS_URL = "DANACO_NEXUS_2_JWKS_URL"
DATABASE_URL_FILE = "DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE"
EDIT_WINDOW = "DANACO_NEXUS_2_CHAT_EDIT_WINDOW_SECONDS"
#: Wiadomość można domyślnie edytować przez tyle sekund od wysłania.
DEFAULT_EDIT_WINDOW_SECONDS = 900
API_PORT = "DANACO_NEXUS_2_CHAT_API_PORT"
INTERNAL_PORT = "DANACO_NEXUS_2_CHAT_INTERNAL_PORT"
VERSION = "DANACO_NEXUS_2_CHAT_VERSION"
#: Gniazdo ulotnej instancji Valkey (skrzynki brokera, obecność, limity); bez niej broker używa
#: instancji szyny zdarzeń.
EPHEMERAL_SOCKET = "DANACO_NEXUS_2_CHAT_VALKEY_SOCKET"
EPHEMERAL_USERNAME = "DANACO_NEXUS_2_CHAT_VALKEY_USERNAME"
EPHEMERAL_PASSWORD_FILE = "DANACO_NEXUS_2_CHAT_VALKEY_PASSWORD_FILE"
LISTEN_HOST = "127.0.0.1"
PACKAGE_NAME = "nexus-chat-api"
MIN_PORT = 1024
MAX_PORT = 65535
REQUIRED = (ENVIRONMENT, DATABASE_URL_FILE, ISSUER, bus_config.SOCKET_VARIABLE)


class SettingsError(ValueError):
    """Niepoprawna konfiguracja; komunikat wymienia nazwy zmiennych, nigdy ich wartości."""


@dataclass(frozen=True)
class Settings:
    environment: str
    version: str
    api_port: int
    internal_port: int
    database_url: str
    issuer: str
    jwks_url: str
    event_bus: EventBusSettings
    edit_window_seconds: int = DEFAULT_EDIT_WINDOW_SECONDS
    ephemeral: EventBusSettings | None = None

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
    if not raw.isdigit() or not MIN_PORT <= int(raw) <= MAX_PORT:
        raise ValueError(f"{variable} musi być portem {MIN_PORT}-{MAX_PORT}")
    return int(raw)


def _event_bus(environ: Mapping[str, str]) -> EventBusSettings:
    password_variable = bus_config.PASSWORD_FILE_VARIABLE
    return EventBusSettings(
        environment=environ[ENVIRONMENT],
        valkey_socket=environ[bus_config.SOCKET_VARIABLE],
        valkey_username=environ.get(bus_config.USERNAME_VARIABLE),
        valkey_password=read_secret(environ, password_variable)
        if environ.get(password_variable)
        else None,
    )


def _ephemeral(environ: Mapping[str, str]) -> EventBusSettings | None:
    socket = environ.get(EPHEMERAL_SOCKET)
    if not socket:
        return None
    return EventBusSettings(
        environment=environ[ENVIRONMENT],
        valkey_socket=socket,
        valkey_username=environ.get(EPHEMERAL_USERNAME),
        valkey_password=read_secret(environ, EPHEMERAL_PASSWORD_FILE)
        if environ.get(EPHEMERAL_PASSWORD_FILE)
        else None,
    )


def _edit_window(environ: Mapping[str, str]) -> int:
    raw = environ.get(EDIT_WINDOW)
    if raw is None:
        return DEFAULT_EDIT_WINDOW_SECONDS
    if not raw.isdigit():
        raise ValueError(f"{EDIT_WINDOW} musi być liczbą sekund")
    return int(raw)


def _build(environ: Mapping[str, str]) -> Settings:
    api_port = _port(environ, API_PORT, ports.API_PORT)
    internal_port = _port(environ, INTERNAL_PORT, ports.INTERNAL_PORT)
    if api_port == internal_port:
        raise ValueError(f"{API_PORT} i {INTERNAL_PORT} muszą wskazywać różne porty")
    database_url = read_secret(environ, DATABASE_URL_FILE)
    if not database_url:
        raise ValueError(f"plik wskazany zmienną {DATABASE_URL_FILE} jest pusty")
    issuer = environ[ISSUER].rstrip("/")
    return Settings(
        environment=environ[ENVIRONMENT],
        version=environ.get(VERSION) or metadata.version(PACKAGE_NAME),
        api_port=api_port,
        internal_port=internal_port,
        database_url=database_url,
        issuer=issuer,
        jwks_url=environ.get(JWKS_URL) or f"{issuer}/.well-known/jwks.json",
        event_bus=_event_bus(environ),
        edit_window_seconds=_edit_window(environ),
        ephemeral=_ephemeral(environ),
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
