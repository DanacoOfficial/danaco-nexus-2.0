# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/environment.py
# Responsibility:   Implements environment.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Konfiguracja potoku wydań ze zmiennych środowiska `DANACO_NEXUS_2_RELEASES_*`."""

from __future__ import annotations

import os
from pathlib import Path

from .errors import UsageError

RELEASES_VARIABLE = "DANACO_NEXUS_2_RELEASES_DIR"
LOCKS_VARIABLE = "DANACO_NEXUS_2_RELEASES_LOCKS_DIR"
PUBLISHED_VARIABLE = "DANACO_NEXUS_2_RELEASES_PUBLISHED_FILE"
SOURCES_VARIABLE = "DANACO_NEXUS_2_RELEASES_SOURCES_DIR"
SIGNING_KEY_VARIABLE = "DANACO_NEXUS_2_RELEASES_SIGNING_KEY"
SIGNING_PASSWORD_VARIABLE = "DANACO_NEXUS_2_RELEASES_SIGNING_PASSWORD_FILE"  # noqa: S105 - nazwa zmiennej środowiska, nie hasło
PUBLIC_KEY_VARIABLE = "DANACO_NEXUS_2_RELEASES_PUBLIC_KEY"
SEAL_COMMAND_VARIABLE = "DANACO_NEXUS_2_RELEASES_SEAL_COMMAND"
REMOVE_COMMAND_VARIABLE = "DANACO_NEXUS_2_RELEASES_REMOVE_COMMAND"
WAIT_VARIABLE = "DANACO_NEXUS_2_RELEASES_WAIT_S"
NPM_REGISTRY_VARIABLE = "DANACO_NEXUS_2_RELEASES_NPM_REGISTRY"
PYTHON_INDEX_VARIABLE = "DANACO_NEXUS_2_RELEASES_PYTHON_INDEX"
TEST_TIMEOUT_VARIABLE = "DANACO_NEXUS_2_RELEASES_TEST_TIMEOUT_S"
FREE_LIST_VARIABLE = "DANACO_NEXUS_2_RELEASES_FREE_LIST"
TOOL_VERSIONS_VARIABLE = "DANACO_NEXUS_2_RELEASES_TOOL_VERSIONS"
TEMPLATE_VARIABLE = "DANACO_NEXUS_2_RELEASES_TEMPLATE_DIR"


def optional_path(variable: str) -> Path | None:
    """Ścieżka ze zmiennej środowiska albo `None`, gdy zmienna jest pusta."""
    value = os.environ.get(variable)
    return Path(value) if value else None


def required_path(argument: Path | None, variable: str, description: str) -> Path:
    """Wartość argumentu wiersza poleceń albo zmiennej środowiska; brak obu to błąd użycia."""
    value = argument or optional_path(variable)
    if value is None:
        raise UsageError(f"Podaj {description} (opcja albo zmienna {variable}).")
    return value


def npm_registry() -> str | None:
    """Funkcja zwraca adres rejestru pakietów npm przestrzeni `@nexus`, z końcowym ukośnikiem."""
    value = os.environ.get(NPM_REGISTRY_VARIABLE)
    return value.rstrip("/") + "/" if value else None


def python_index() -> str | None:
    """Funkcja zwraca adres indeksu pakietów Pythona (PEP 503), z końcowym ukośnikiem."""
    value = os.environ.get(PYTHON_INDEX_VARIABLE)
    return value.rstrip("/") + "/" if value else None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
