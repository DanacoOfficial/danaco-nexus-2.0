# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/connection.py
# Responsibility:   Implements connection.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Klient Valkey przez gniazdo uniksowe."""

import valkey.asyncio as valkey_asyncio

from nexus_events.config import EventBusSettings

DEFAULT_SOCKET_TIMEOUT_SECONDS = 15.0


def connect(
    settings: EventBusSettings, socket_timeout: float = DEFAULT_SOCKET_TIMEOUT_SECONDS
) -> valkey_asyncio.Valkey:
    """Klient zwracający napisy; połączenia otwiera dopiero pierwsze polecenie.

    Limit czasu odczytu musi być dłuższy niż `BLOCK` odczytu grupy, inaczej każde oczekiwanie
    na nowe wpisy kończyłoby się błędem limitu.
    """
    return valkey_asyncio.Valkey(
        unix_socket_path=settings.valkey_socket,
        username=settings.valkey_username,
        password=settings.valkey_password,
        decode_responses=True,
        socket_timeout=socket_timeout,
        health_check_interval=30,
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
