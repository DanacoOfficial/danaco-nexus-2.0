# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_prune.py
# Responsibility:   Implements test_prune.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Sprzątanie rejestru: ochrona wersji wskazanych i usuwanie przez kosz."""

from __future__ import annotations

import json
import stat
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from conftest import WERSJE as VERSIONS
from nexus_releases.channels import rollback, set_channel
from nexus_releases.errors import LockBusy, ReleaseError
from nexus_releases.lock import Lock
from nexus_releases.prune import (
    REMOVE_COMMAND_VARIABLE,
    lockfile_versions,
    protected_versions,
    prune,
    remove_version,
)
from nexus_releases.storage import Store
from nexus_releases.symlinks import repoint
from nexus_releases.version import harden
from nexus_releases.versions import version_list


def prepare_channels(store: Store) -> None:
    """Przedsionek stoi na Z[6]; wewnętrzna na Z[7] z poprzednimi Z[3], Z[2], Z[1]."""
    for version in VERSIONS[:7]:
        set_channel(store, "internal", version, wait_s=0)
    set_channel(store, "staging", VERSIONS[6], wait_s=0)
    rollback(store, "internal", 1, wait_s=0)
    rollback(store, "internal", 2, wait_s=0)
    set_channel(store, "internal", VERSIONS[7], wait_s=0)


def remover(removed: list[Path]) -> Callable[[Path], None]:
    def remove(path: Path) -> None:
        removed.append(path)
        for entry in sorted(path.rglob("*"), reverse=True):
            if entry.is_dir():
                entry.rmdir()
            else:
                entry.unlink()
        path.rmdir()

    return remove


def test_preview_removes_nothing_and_execution_keeps_pointed(store: Store) -> None:
    prepare_channels(store)
    removed: list[Path] = []
    plan = prune(store, latest=1, remove=remover(removed))
    assert plan == [VERSIONS[0], VERSIONS[4], VERSIONS[5]]
    assert removed == [] and version_list(store.wersje) == VERSIONS

    prune(store, latest=1, execute=True, remove=remover(removed))
    assert version_list(store.wersje) == [VERSIONS[1], VERSIONS[2], VERSIONS[3], VERSIONS[6], VERSIONS[7]]
    assert removed == [store.wersje / VERSIONS[0], store.wersje / VERSIONS[4], store.wersje / VERSIONS[5]]


def test_latest_are_protected_even_without_links(store: Store) -> None:
    assert protected_versions(store, latest=3) == set(VERSIONS[-3:])
    assert protected_versions(store, latest=0) == set()


def test_protects_versions_pointed_by_environment_and_lockfile(store: Store, tmp_path: Path) -> None:
    current = tmp_path / "environments" / "production" / "identity" / "app"
    current.parent.mkdir(parents=True)
    repoint(current, store.wersje / VERSIONS[1] / "files")
    lockfile = tmp_path / "components.lock.json"
    lockfile.write_text(json.dumps({"components": {"identity": {"version": VERSIONS[2]}}}))
    protected = protected_versions(
        store,
        environment_links=[current, tmp_path / "brak"],
        lockfiles=[(lockfile, "identity"), (lockfile, "billing")],
        latest=0,
    )
    assert protected == {VERSIONS[1], VERSIONS[2]}


def test_lockfile_without_component_and_corrupted(tmp_path: Path) -> None:
    lockfile = tmp_path / "zamek.json"
    lockfile.write_text("{}")
    assert lockfile_versions(lockfile, "identity") == set()
    lockfile.write_text("{zepsuty")
    with pytest.raises(ReleaseError, match="zamek"):
        lockfile_versions(lockfile, "identity")


def test_pruning_waits_for_channel_lock(
    store: Store, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_WAIT_S", "0.2")
    prepare_channels(store)
    lock = Lock(store.lock_path("internal"), wait_s=0)
    with lock, pytest.raises(LockBusy):
        prune(store, latest=1, execute=True, remove=lambda _: None)
    assert version_list(store.wersje) == VERSIONS


@pytest.fixture
def fakes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """`sudo` i polecenie kosza jako skrypty zapisujące wywołania; usuwają tylko w tmp_path."""
    directory = tmp_path / "bin"
    directory.mkdir()
    dziennik = tmp_path / "wywolania.log"
    sudo = directory / "sudo"
    sudo.write_text(f'#!/bin/sh\necho "sudo $*" >> {dziennik}\nshift\nexec "$@"\n')
    trash = directory / "kosz-rm"
    trash.write_text(
        f'#!/bin/sh\necho "rm $*" >> {dziennik}\n'
        'for ostatni; do :; done\nchmod -R u+w "$ostatni"\nexec /usr/bin/rm "$@"\n'
    )
    for script in (sudo, trash):
        script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{directory}:/usr/bin:/bin")
    monkeypatch.setenv(REMOVE_COMMAND_VARIABLE, str(trash))
    yield dziennik


def test_regular_version_goes_to_trash_without_sudo(store: Store, fakes: Path) -> None:
    cel = store.wersje / VERSIONS[0]
    remove_version(cel)
    assert not cel.exists()
    calls = fakes.read_text()
    assert f"rm -rf {cel}" in calls and "sudo" not in calls


def test_hardened_version_goes_through_sudo(store: Store, fakes: Path) -> None:
    cel = store.wersje / VERSIONS[1]
    harden(cel)
    assert not stat.S_IMODE(cel.stat().st_mode) & 0o222
    remove_version(cel)
    assert not cel.exists()
    assert f"sudo -n {fakes.parent / 'bin' / 'kosz-rm'} -rf {cel}" in fakes.read_text()


def test_failed_removal_is_release_error(
    store: Store, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    failed = tmp_path / "nieudane-rm"
    failed.write_text("#!/bin/sh\necho brak uprawnien >&2\nexit 3\n")
    failed.chmod(0o755)
    monkeypatch.setenv(REMOVE_COMMAND_VARIABLE, str(failed))
    with pytest.raises(ReleaseError, match="brak uprawnien"):
        remove_version(store.wersje / VERSIONS[0])
    assert (store.wersje / VERSIONS[0]).is_dir()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
