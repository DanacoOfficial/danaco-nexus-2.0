# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wersja składnika z kanału `internal` jako punkt odniesienia kontroli „Pokrycie”, „Schematy kontraktów” i „Migracje wstecznie zgodne”."""

from __future__ import annotations

from pathlib import Path

from ...storage import magazyn_skladnika
from ...symlinks import nazwa_wersji
from ..context import Context

BASE_CHANNEL = "internal"


def base_version_directory(context: Context) -> Path | None:
    """Katalog wersji z kanału `internal`; `None` bez rejestru albo bez wydanej wersji."""
    if context.releases_dir is None:
        return None
    storage = magazyn_skladnika(
        context.releases_dir, str(context.release["id"]), context.releases_dir
    )
    version = nazwa_wersji(storage.kanal(BASE_CHANNEL))
    return None if version is None else storage.wersje / version
