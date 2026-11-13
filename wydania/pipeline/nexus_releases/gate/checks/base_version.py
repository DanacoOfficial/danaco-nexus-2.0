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
