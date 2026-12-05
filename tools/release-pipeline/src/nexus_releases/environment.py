# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Konfiguracja potoku wydań ze zmiennych środowiska `NEXUS_RELEASES_*`."""

from __future__ import annotations

import os
from pathlib import Path

from .errors import UsageError

RELEASES_VARIABLE = "NEXUS_RELEASES_DIR"
LOCKS_VARIABLE = "NEXUS_RELEASES_LOCKS_DIR"
PUBLISHED_VARIABLE = "NEXUS_RELEASES_PUBLISHED_FILE"
SOURCES_VARIABLE = "NEXUS_RELEASES_SOURCES_DIR"
SIGNING_KEY_VARIABLE = "NEXUS_RELEASES_SIGNING_KEY"
SIGNING_PASSWORD_VARIABLE = "NEXUS_RELEASES_SIGNING_PASSWORD_FILE"  # noqa: S105 - nazwa zmiennej środowiska, nie hasło
PUBLIC_KEY_VARIABLE = "NEXUS_RELEASES_PUBLIC_KEY"
SEAL_COMMAND_VARIABLE = "NEXUS_RELEASES_SEAL_COMMAND"
REMOVE_COMMAND_VARIABLE = "NEXUS_RELEASES_REMOVE_COMMAND"
WAIT_VARIABLE = "NEXUS_RELEASES_WAIT_S"
NPM_REGISTRY_VARIABLE = "NEXUS_RELEASES_NPM_REGISTRY"
PYTHON_INDEX_VARIABLE = "NEXUS_RELEASES_PYTHON_INDEX"
TEST_TIMEOUT_VARIABLE = "NEXUS_RELEASES_TEST_TIMEOUT_S"
FREE_LIST_VARIABLE = "NEXUS_RELEASES_FREE_LIST"
TOOL_VERSIONS_VARIABLE = "NEXUS_RELEASES_TOOL_VERSIONS"
TEMPLATE_VARIABLE = "NEXUS_RELEASES_TEMPLATE_DIR"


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
    """Adres rejestru pakietów npm przestrzeni `@nexus`, z końcowym ukośnikiem."""
    value = os.environ.get(NPM_REGISTRY_VARIABLE)
    return value.rstrip("/") + "/" if value else None


def python_index() -> str | None:
    """Adres indeksu pakietów Pythona (PEP 503), z końcowym ukośnikiem."""
    value = os.environ.get(PYTHON_INDEX_VARIABLE)
    return value.rstrip("/") + "/" if value else None
