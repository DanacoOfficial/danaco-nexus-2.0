# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/process.py
# Responsibility:   Implements process.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Punkt wejścia procesu: ustawienia, dziennik, kontrole zdrowia, metryki i nasłuch."""

from __future__ import annotations

import asyncio
import sys

from nexus_builder_domain.health import HealthRegistry
from nexus_builder_domain.logging_setup import configure_logging
from nexus_builder_domain.metrics import Metrics
from nexus_builder_domain.settings import Role, Settings, SettingsError

from .checks import register_checks
from .factory import create_listeners
from .server import serve

CONFIGURATION_ERROR_EXIT_CODE = 78


def _prepare(role: Role) -> tuple[Settings, HealthRegistry, Metrics]:
    settings = Settings.from_environment(role)
    metrics = Metrics.create(settings.version, role.value)
    health = HealthRegistry(settings.health_refresh_seconds)
    health.observer = lambda name, ok: metrics.dependency_up.labels(name).set(1 if ok else 0)
    register_checks(settings, health)
    return settings, health, metrics


def run(role: Role) -> None:
    try:
        settings, health, metrics = _prepare(role)
    except SettingsError as error:
        sys.stderr.write(f"Błąd konfiguracji: {error}\n")
        raise SystemExit(CONFIGURATION_ERROR_EXIT_CODE) from error
    configure_logging(settings.log_level)
    listeners = create_listeners(settings, health, metrics)
    asyncio.run(serve(listeners, health, settings.log_level))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
