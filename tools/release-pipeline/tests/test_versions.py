# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_versions.py
# Responsibility:   Implements test_versions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Lista wersji z kanałami i danymi z manifestu."""

from __future__ import annotations

import json
import os

import pytest

from conftest import WERSJE as VERSIONS
from nexus_releases.channels import set_channel
from nexus_releases.errors import IntegrityError
from nexus_releases.storage import Store
from nexus_releases.versions import version_infos, version_list


def test_version_list_skips_hidden_temporary_entries_and_files(store: Store) -> None:
    (store.wersje / ".ukryta").mkdir()
    (store.wersje / "20260109-120000-abc0009.tmp").mkdir()
    (store.wersje / "plik.txt").write_text("x")
    assert version_list(store.wersje) == VERSIONS


def test_version_list_without_directory_is_empty(store: Store) -> None:
    assert version_list(store.wersje / "brak") == []


def test_infos_join_channels_with_manifest(store: Store) -> None:
    for version in VERSIONS[:3]:
        set_channel(store, "internal", version, wait_s=0)
    set_channel(store, "staging", VERSIONS[3], wait_s=0)
    manifest = {
        "commit": "9c0d11aa5e3f",
        "source": {"pull_request": 41},
        "rollback_floor": VERSIONS[0],
    }
    (store.wersje / VERSIONS[2] / "manifest.json").write_text(json.dumps(manifest))

    infos = {description.version: description for description in version_infos(store)}
    assert len(infos) == len(VERSIONS)
    current = infos[VERSIONS[2]]
    assert current.channels == ("internal",)
    assert (current.commit, current.pull_request, current.rollback_floor) == (
        "9c0d11aa5e3f",
        41,
        VERSIONS[0],
    )
    assert current.accepted is not None and current.accepted.endswith("Z")
    assert not current.rollback_targets
    assert infos[VERSIONS[1]].channels == ("internal-previous/1",)
    assert infos[VERSIONS[1]].rollback_targets
    assert infos[VERSIONS[3]].channels == ("staging",)
    assert infos[VERSIONS[7]].channels == ()
    assert infos[VERSIONS[7]].commit is None and infos[VERSIONS[7]].accepted is None


def test_manifest_signature_sets_acceptance_date(store: Store) -> None:
    version = store.wersje / VERSIONS[0]
    (version / "manifest.json").write_text("{}")
    (version / "manifest.json.bundle").write_text("{}")
    os.utime(version / "manifest.json.bundle", (1_700_000_000, 1_700_000_000))
    assert version_infos(store)[0].accepted == "2023-11-14T22:13:20Z"


def test_corrupted_manifest_is_integrity_error(store: Store) -> None:
    (store.wersje / VERSIONS[0] / "manifest.json").write_text("{nie json")
    with pytest.raises(IntegrityError, match="manifest"):
        version_infos(store)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
