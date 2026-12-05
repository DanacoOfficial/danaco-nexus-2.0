# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/test_dependency_checks.py
# Responsibility:   Implements test_dependency_checks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole zależności na prawdziwych usługach (w tym samym procesie co test)."""

import psycopg
import pytest
from builder_services import Cluster, ValkeyServer, check_passes
from nexus_builder_api.checks import database_check, valkey_check
from valkey.exceptions import ConnectionError as ValkeyConnectionError


async def test_database_check_passes_for_running_cluster(cluster: Cluster) -> None:
    assert await check_passes(database_check(cluster.conninfo))


async def test_database_check_fails_for_unreachable_cluster(cluster: Cluster) -> None:
    unreachable = cluster.conninfo.replace("port=", "port=1")
    with pytest.raises(psycopg.OperationalError):
        await database_check(unreachable)()


async def test_valkey_check_passes_for_running_server(valkey: ValkeyServer) -> None:
    assert await check_passes(valkey_check(valkey.url))


async def test_valkey_check_fails_after_server_stops(valkey: ValkeyServer) -> None:
    valkey.stop()
    with pytest.raises(ValkeyConnectionError):
        await valkey_check(valkey.url)()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
