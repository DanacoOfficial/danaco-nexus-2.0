# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/base_version.py
# Responsibility:   Implements base_version.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wersja składnika z kanału `internal` jako punkt odniesienia kontroli „Pokrycie”, „Schematy
kontraktów” i „Migracje wstecznie zgodne”."""

from __future__ import annotations

from pathlib import Path

from ...storage import component_store
from ...symlinks import version_name
from ..context import Context

BASE_CHANNEL = "internal"


def base_version_directory(context: Context) -> Path | None:
    """Funkcja zwraca katalog wersji z kanału `internal`; bez rejestru albo bez wydanej wersji
    zwraca `None`."""
    if context.releases_dir is None:
        return None
    storage = component_store(
        context.releases_dir, str(context.release["id"]), context.releases_dir
    )
    version = version_name(storage.channel(BASE_CHANNEL))
    return None if version is None else storage.wersje / version

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
