# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Ścieżki instancji szyny zdarzeń: plik ACL, hasło administratora i gniazdo."""

from __future__ import annotations

from pathlib import Path

from .secrets_manifest import katalog_danych_wspolnych, katalog_wspolny
from .system_settings import KATALOG_GNIAZD

ADMIN_ACCESS_FILE = "valkey-events-admin"
SOCKET_NAME = "valkey-events.sock"


def acl_path(root: Path, instance: str) -> Path:
    return katalog_danych_wspolnych(root, instance) / "valkey-events" / "users.acl"


def admin_password_path(root: Path, instance: str) -> Path:
    return katalog_wspolny(root, instance) / ADMIN_ACCESS_FILE


def socket_path(instance: str) -> str:
    return f"{KATALOG_GNIAZD}/{instance}/{SOCKET_NAME}"
