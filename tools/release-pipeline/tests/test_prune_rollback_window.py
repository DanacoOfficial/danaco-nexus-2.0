# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_prune_rollback_window.py
# Responsibility:   Implements test_prune_rollback_window.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Sprzątanie z ochroną okna cofnięcia: zamki wersji ekosystemu z kanałów i ich poprzednich."""

from __future__ import annotations

import json

import pytest

from conftest import WERSJE as VERSIONS
from nexus_releases.channels import set_channel
from nexus_releases.cli import main
from nexus_releases.errors import IntegrityError, LockBusy
from nexus_releases.lock import Lock
from nexus_releases.prune import prune, rollback_window_lockfiles
from nexus_releases.release_integrity import LOCKFILE_NAME
from nexus_releases.storage import Store, ecosystem_store
from nexus_releases.versions import channel_references, version_list

ECOSYSTEM_VERSIONS = [f"2026020{numer}-100000-ec0000{numer}" for numer in range(1, 7)]


def compose_lockfile(ecosystem: Store, ecosystem_version: str, component_version: str | None) -> None:
    directory = ecosystem.wersje / ecosystem_version
    directory.mkdir(parents=True, exist_ok=True)
    components = {"identity": {"version": component_version}} if component_version else {}
    (directory / LOCKFILE_NAME).write_text(json.dumps({"components": components}))


@pytest.fixture
def ecosystem(store: Store) -> Store:
    """Produkcja ekosystemu stoi na zamku 6 — wersja Z[5], poprzednie 1-5 — Z[4], Z[3], Z[2], Z[1],
    Z[0].

    Kanał `test` stoi na pierwszym zamku (Z[0]); wersje Z[6] i Z[7] nie są w żadnym zamku.
    """
    composed = ecosystem_store(store.wersje.parents[2], store.locks)
    for numer, version in enumerate(ECOSYSTEM_VERSIONS):
        compose_lockfile(composed, version, VERSIONS[numer])
        set_channel(composed, "production", version, wait_s=0)
    set_channel(composed, "test", ECOSYSTEM_VERSIONS[0], wait_s=0)
    return composed


def test_lockfiles_cover_channels_and_previous(ecosystem: Store) -> None:
    lockfiles = rollback_window_lockfiles(ecosystem, "identity")
    assert sorted(channel_references(ecosystem)) == ECOSYSTEM_VERSIONS
    assert [lockfile.parent.name for lockfile, _ in lockfiles] == ECOSYSTEM_VERSIONS
    assert {identifier for _, identifier in lockfiles} == {"identity"}


def test_prune_keeps_lockfile_versions_of_rollback_window(
    store: Store, ecosystem: Store
) -> None:
    plan = prune(store, latest=0, rollback_window=(ecosystem, "identity"))
    assert plan == [VERSIONS[6], VERSIONS[7]]
    protected = {
        w
        for lockfile, _ in rollback_window_lockfiles(ecosystem, "identity")
        for w in [json.loads(lockfile.read_text())["components"]["identity"]["version"]]
    }
    assert protected == set(VERSIONS[:6])


def test_version_leaving_rollback_window_stops_being_protected(
    store: Store, ecosystem: Store
) -> None:
    compose_lockfile(ecosystem, "20260207-100000-ec00007", VERSIONS[6])
    set_channel(ecosystem, "production", "20260207-100000-ec00007", wait_s=0)
    # Lista poprzednich ma 5 miejsc: zamek 1 (wersja Z[0]) wypadł z okna, ale kanał test go trzyma.
    assert VERSIONS[0] not in [
        json.loads((ecosystem.wersje / w / LOCKFILE_NAME).read_text())["components"]["identity"][
            "version"
        ]
        for w in ECOSYSTEM_VERSIONS[1:]
    ]
    assert prune(store, latest=0, rollback_window=(ecosystem, "identity")) == [VERSIONS[7]]
    for version in [*ECOSYSTEM_VERSIONS[1:], "20260207-100000-ec00007"]:
        set_channel(ecosystem, "test", version, wait_s=0)
    # Wersja ekosystemu 1 zeszła z listy poprzednich kanału test, więc jej zamek nie chroni Z[0].
    assert prune(store, latest=0, rollback_window=(ecosystem, "identity")) == [VERSIONS[0], VERSIONS[7]]


def test_without_rollback_window_lockfile_versions_are_not_protected(store: Store) -> None:
    assert prune(store, latest=0) == VERSIONS


def test_lockfile_of_pointed_ecosystem_version_is_required(
    store: Store, ecosystem: Store
) -> None:
    (ecosystem.wersje / ECOSYSTEM_VERSIONS[2] / LOCKFILE_NAME).unlink()
    with pytest.raises(IntegrityError, match=ECOSYSTEM_VERSIONS[2]):
        prune(
            store,
            latest=0,
            execute=True,
            remove=lambda _: None,
            rollback_window=(ecosystem, "identity"),
        )
    assert version_list(store.wersje) == VERSIONS


def test_lockfile_without_our_component_protects_nothing(store: Store, ecosystem: Store) -> None:
    for version in ECOSYSTEM_VERSIONS:
        compose_lockfile(ecosystem, version, None)
    assert prune(store, latest=0, rollback_window=(ecosystem, "identity")) == VERSIONS


def test_pruning_waits_for_ecosystem_channel_lock(
    store: Store, ecosystem: Store, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_WAIT_S", "0.2")
    with Lock(ecosystem.lock_path("production"), wait_s=0), pytest.raises(LockBusy):
        prune(
            store,
            latest=0,
            execute=True,
            remove=lambda _: None,
            rollback_window=(ecosystem, "identity"),
        )
    assert version_list(store.wersje) == VERSIONS


def test_prune_command_protects_lockfile_versions(
    store: Store, ecosystem: Store, capsys: pytest.CaptureFixture[str]
) -> None:
    registry = store.wersje.parents[2]
    arguments = ["--releases", str(registry), "--locks", str(store.locks)]
    assert main([*arguments, "--component", "identity", "prune", "--keep-latest", "0"]) == 0
    output = capsys.readouterr().out
    assert "do usunięcia (podgląd, bez --execute): 2" in output
    assert VERSIONS[6] in output and VERSIONS[7] in output and VERSIONS[5] not in output
    assert main([*arguments, "--ecosystem", "prune", "--keep-latest", "0"]) == 0
    assert "podgląd" in capsys.readouterr().out

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
