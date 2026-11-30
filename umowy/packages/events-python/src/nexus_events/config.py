# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Ustawienia połączenia z szyną: środowisko, gniazdo Valkey i dane konta ACL."""

import os
import socket
from dataclasses import dataclass
from pathlib import Path

from nexus_events.streams import key_prefix

ENVIRONMENT_VARIABLE = "NEXUS_ENVIRONMENT"
SOCKET_VARIABLE = "NEXUS_EVENTS_VALKEY_SOCKET"
USERNAME_VARIABLE = "NEXUS_EVENTS_VALKEY_USER"
PASSWORD_FILE_VARIABLE = "NEXUS_EVENTS_VALKEY_PASSWORD_FILE"  # noqa: S105 - nazwa zmiennej


class SettingsError(ValueError):
    pass


@dataclass(frozen=True)
class EventBusSettings:
    environment: str
    valkey_socket: str
    valkey_username: str | None = None
    valkey_password: str | None = None

    def __post_init__(self) -> None:
        key_prefix(self.environment)

    @classmethod
    def from_environment(cls) -> "EventBusSettings":
        """Hasło wyłącznie z pliku wskazanego zmienną, nigdy wprost ze zmiennej."""
        missing = [n for n in (ENVIRONMENT_VARIABLE, SOCKET_VARIABLE) if not os.environ.get(n)]
        if missing:
            raise SettingsError(f"brak zmiennych środowiska: {', '.join(missing)}")
        password_file = os.environ.get(PASSWORD_FILE_VARIABLE)
        password = (
            Path(password_file).read_text(encoding="utf-8").strip() if password_file else None
        )
        return cls(
            environment=os.environ[ENVIRONMENT_VARIABLE],
            valkey_socket=os.environ[SOCKET_VARIABLE],
            valkey_username=os.environ.get(USERNAME_VARIABLE),
            valkey_password=password,
        )


def consumer_name() -> str:
    """Nazwa konsumenta w grupie: `<host>-<pid>`."""
    return f"{socket.gethostname()}-{os.getpid()}"
