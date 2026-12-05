# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/test_checks.py
# Responsibility:   Implements test_checks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rejestracja kontroli i limity czasu połączeń, bez uruchamiania usług."""

import psycopg
import pytest
from settings import make_settings
from valkey.asyncio import Valkey

from nexus_identity.checks import database_check, register_checks, valkey_check
from nexus_identity.health import CheckKind, CheckResult, HealthRegistry

CONNECT_TIMEOUT = 2


class Stop(Exception):
    """Przerywa kontrolę po przechwyceniu argumentów połączenia."""


def test_all_dependency_checks_are_registered() -> None:
    registry = HealthRegistry(refresh_seconds=10)
    register_checks(make_settings(), registry)
    assert registry.report(CheckKind.LIGHT) == [
        CheckResult("database", False),
        CheckResult("valkey", False),
    ]
    assert [result.name for result in registry.report(CheckKind.HEAVY)] == [
        "database",
        "valkey",
        "migrations",
    ]


async def test_database_check_limits_connect_time(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    async def connect(conninfo: str, **options: object) -> None:
        captured.update(options)
        raise Stop

    monkeypatch.setattr(psycopg.AsyncConnection, "connect", connect)
    with pytest.raises(Stop):
        await database_check("")()
    assert captured["connect_timeout"] == CONNECT_TIMEOUT


async def test_valkey_check_limits_connect_time(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def from_url(url: str, **options: object) -> None:
        captured.update(options)
        raise Stop

    monkeypatch.setattr(Valkey, "from_url", from_url)
    with pytest.raises(Stop):
        await valkey_check("valkey://127.0.0.1:1/0", None)()
    assert captured["socket_connect_timeout"] == CONNECT_TIMEOUT

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
