# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/prune.py
# Responsibility:   Implements prune.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Sprzątanie rejestru: usuwa wersje, których nic nie wskazuje, poleceniem usuwania (kosz)."""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable, Iterable
from contextlib import ExitStack
from pathlib import Path

from .environment import REMOVE_COMMAND_VARIABLE
from .errors import IntegrityError, ReleaseError
from .lock import under_lock
from .release_integrity import LOCKFILE_NAME
from .storage import Store
from .symlinks import version_name
from .versions import channel_references, version_list

DEFAULT_REMOVE_COMMAND = "rm"
DEFAULT_KEEP_LATEST = 20


def lockfile_versions(lockfile: Path, identifier: str) -> set[str]:
    """Klasa przechowuje wersję składnika przypiętą w `components.lock.json` ekosystemu."""
    try:
        entry = json.loads(lockfile.read_text(encoding="utf-8")).get("components", {})
    except json.JSONDecodeError as error:
        raise IntegrityError(f"{lockfile}: zamek nie jest poprawnym JSON ({error}).") from error
    version = (entry.get(identifier) or {}).get("version")
    return {version} if version else set()


def rollback_window_lockfiles(ecosystem: Store, identifier: str) -> list[tuple[Path, str]]:
    """Zamki wersji ekosystemu, do których da się cofnąć: wskazane kanałem albo poprzednimi 1-5.

    Zamek, którego nie ma, to błąd: bez niego nie wiadomo, jakie wersje składnika chroni cofnięcie.
    """
    lockfiles = []
    for version in sorted(channel_references(ecosystem)):
        lockfile = ecosystem.wersje / version / LOCKFILE_NAME
        if not lockfile.is_file():
            raise IntegrityError(
                f"Wersja ekosystemu {version} wskazana kanałem nie ma {LOCKFILE_NAME}."
            )
        lockfiles.append((lockfile, identifier))
    return lockfiles


def protected_versions(
    store: Store,
    *,
    environment_links: Iterable[Path] = (),
    lockfiles: Iterable[tuple[Path, str]] = (),
    latest: int = DEFAULT_KEEP_LATEST,
) -> set[str]:
    """Wersje, których nie wolno usunąć: wskazane kanałem, środowiskiem, zamkiem albo najnowsze."""
    protected = set(channel_references(store))
    protected.update(
        version for version in map(version_name, environment_links) if version is not None
    )
    for lockfile, identifier in lockfiles:
        protected |= lockfile_versions(lockfile, identifier)
    protected.update(version_list(store.wersje)[-latest:] if latest > 0 else [])
    return protected


def remove_command() -> list[str]:
    return [os.environ.get(REMOVE_COMMAND_VARIABLE, DEFAULT_REMOVE_COMMAND)]


def remove_version(path: Path, command: list[str] | None = None) -> None:
    """Usuwa wersję poleceniem kosza; utwardzoną (cudzą albo bez zapisu) przez `sudo -n`."""
    rm = command or remove_command()
    own = path.stat().st_uid == os.geteuid() and os.access(path, os.W_OK)
    command = [*rm, "-rf", str(path)] if own else ["sudo", "-n", *rm, "-rf", str(path)]
    # Wektor argumentów bez powłoki; ścieżka pochodzi z listy wersji rejestru.
    result = subprocess.run(command, capture_output=True, text=True, check=False)  # noqa: S603
    if result.returncode != 0:
        raise ReleaseError(f"Nie udało się usunąć {path}: {result.stderr.strip()}")


def prune(
    store: Store,
    *,
    execute: bool = False,
    remove: Callable[[Path], None] = remove_version,
    environment_links: Iterable[Path] = (),
    lockfiles: Iterable[tuple[Path, str]] = (),
    rollback_window: tuple[Store, str] | None = None,
    latest: int = DEFAULT_KEEP_LATEST,
) -> list[str]:
    """Zwraca wersje do usunięcia; bez `wykonaj` niczego nie rusza.

    Plan i usuwanie biegną pod blokadami kanałów, więc promocja nie wskaże wersji
    w chwili, gdy sprzątanie ją kasuje. `okno_cofniecia` to magazyn ekosystemu i identyfikator
    składnika: wersje składnika przypięte w zamkach wersji ekosystemu z kanałów (z poprzednimi)
    zostają, a blokady kanałów ekosystemu są zajęte razem z blokadami składnika.
    """
    links = list(environment_links)
    stores = [store] + ([rollback_window[0]] if rollback_window else [])
    with ExitStack() as stack:
        locks = {m.lock_path(k) for m in stores for k in m.allowed_channels}
        for path in sorted(locks):
            stack.enter_context(under_lock(path))
        lockfile_list = [*lockfiles, *(rollback_window_lockfiles(*rollback_window) if rollback_window else [])]
        protected = protected_versions(
            store, environment_links=links, lockfiles=lockfile_list, latest=latest
        )
        to_remove = [w for w in version_list(store.wersje) if w not in protected]
        if execute:
            for version in to_remove:
                remove(store.wersje / version)
    return to_remove

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
