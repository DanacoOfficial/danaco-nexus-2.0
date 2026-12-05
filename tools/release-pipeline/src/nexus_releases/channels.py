# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/channels.py
# Responsibility:   Implements channels.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Przestawianie kanałów rejestru i cofnięcie do jednej z pięciu poprzednich wersji."""

from __future__ import annotations

from .errors import UsageError, VersionNotFound
from .lock import Lock, under_lock
from .storage import Store
from .symlinks import (
    PREVIOUS_LIMIT,
    previous,
    repoint,
    save_previous,
    version_name,
    without_duplicates,
)


def current_version(store: Store, channel: str) -> str | None:
    return version_name(store.channel(channel))


def previous_versions(store: Store, channel: str) -> list[str]:
    return previous(store.previous_directory(channel))


def set_channel(
    store: Store,
    channel: str,
    version: str,
    *,
    lock: Lock | None = None,
    wait_s: float | None = None,
) -> str | None:
    """Ustawia kanał na wersję, dotychczasową odkłada na listę poprzednich; zwraca ją."""
    cel = store.verify_version(version)
    with under_lock(store.lock_path(channel), wait_s, lock):
        previous = current_version(store, channel)
        if previous == version:
            return previous
        history = without_duplicates([previous, *previous_versions(store, channel)])
        history = [old for old in history if old != version]
        # Najpierw lista, potem kanał: przerwanie w połowie zostawia najwyżej wersję wpisaną
        # dwa razy, a nie bieżącą, której historia nie zna.
        save_previous(store.previous_directory(channel), store.wersje, history)
        repoint(store.channel(channel), cel)
        return previous


def rollback(
    store: Store,
    channel: str,
    numer: int = 1,
    *,
    lock: Lock | None = None,
    wait_s: float | None = None,
) -> tuple[str | None, str]:
    """Kieruje kanał na `<kanał>-previous/<numer>`; zwraca (wycofana, nowa bieżąca).

    Wycofana wersja nie wraca na listę, a nowsze od celu z niej wypadają, więc kolejne
    cofnięcie idzie dalej wstecz, a nie do wersji zepsutej.
    """
    if not 1 <= numer <= PREVIOUS_LIMIT:
        raise UsageError(f"Numer poprzedniej wersji to 1-{PREVIOUS_LIMIT}, nie {numer}.")
    with under_lock(store.lock_path(channel), wait_s, lock):
        directory = store.previous_directory(channel)
        cel = version_name(directory / str(numer))
        if cel is None:
            raise VersionNotFound(f"Nie ma poprzedniej wersji nr {numer}.")
        target_path = store.verify_version(cel)
        withdrawn = current_version(store, channel)
        # Najpierw kanał, potem lista: przerwanie w połowie nie zostawia celu bez wskazania.
        repoint(store.channel(channel), target_path)
        rest = [
            version
            for version in without_duplicates(previous(directory, od=numer + 1))
            if version not in (cel, withdrawn)
        ]
        save_previous(directory, store.wersje, rest)
        return withdrawn, cel

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
