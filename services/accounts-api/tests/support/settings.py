# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/support/settings.py
# Responsibility:   Implements settings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia procesu dla testów, bez odczytu środowiska."""

from nexus_identity.config import Role, Settings


def make_settings(role: Role = Role.API) -> Settings:
    return Settings(
        role=role,
        environment="test",
        http_port=9217,
        internal_port=9218,
        database_conninfo="",
        valkey_url="valkey://127.0.0.1:1/0",
        valkey_password=None,
        log_level="WARNING",
        health_refresh_seconds=10,
        version="0.1.0",
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
