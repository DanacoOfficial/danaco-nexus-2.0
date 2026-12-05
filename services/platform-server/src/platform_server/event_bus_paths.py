# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/event_bus_paths.py
# Responsibility:   Implements event_bus_paths.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ścieżki instancji szyny zdarzeń: plik ACL, hasło administratora i gniazdo."""

from __future__ import annotations

from pathlib import Path

from .secrets_manifest import KATALOG_GNIAZD, katalog_danych_wspolnych, katalog_wspolny

ADMIN_ACCESS_FILE = "valkey-events-admin"
SOCKET_NAME = "valkey-events.sock"


def acl_path(root: Path, instance: str) -> Path:
    return katalog_danych_wspolnych(root, instance) / "valkey-events" / "users.acl"


def admin_password_path(root: Path, instance: str) -> Path:
    return katalog_wspolny(root, instance) / ADMIN_ACCESS_FILE


def socket_path(instance: str) -> str:
    return f"{KATALOG_GNIAZD}/{instance}/{SOCKET_NAME}"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
