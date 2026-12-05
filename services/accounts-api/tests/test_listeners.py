# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/test_listeners.py
# Responsibility:   Implements test_listeners.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zestaw nasłuchów procesu zależy od roli."""

from dataclasses import replace

from settings import make_settings

from nexus_identity.app import create_listeners
from nexus_identity.config import Role
from nexus_identity.health import HealthRegistry
from nexus_identity.metrics import Metrics


def test_api_has_public_and_internal_listener(
    healthy_registry: HealthRegistry, metrics: Metrics
) -> None:
    listeners = create_listeners(make_settings(), healthy_registry, metrics)
    assert [listener.port for listener in listeners] == [9217, 9218]


def test_worker_has_no_listener(healthy_registry: HealthRegistry, metrics: Metrics) -> None:
    assert create_listeners(make_settings(Role.WORKER), healthy_registry, metrics) == []


def test_api_without_ports_has_no_listener(
    healthy_registry: HealthRegistry, metrics: Metrics
) -> None:
    settings = replace(make_settings(), http_port=None)
    assert create_listeners(settings, healthy_registry, metrics) == []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
