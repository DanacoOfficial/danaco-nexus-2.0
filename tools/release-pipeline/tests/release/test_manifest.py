# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_manifest.py
# Responsibility:   Implements test_manifest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from datetime import UTC, datetime

import pytest

from nexus_releases.manifest import ManifestError, new_version, validate_manifest
from nexus_releases.storage import valid_version

from .sample import COMMIT, SHA, sample_manifest


def test_valid_manifest_passes() -> None:
    validate_manifest(sample_manifest())


@pytest.mark.parametrize(
    ("changes", "fragment"),
    [
        ({"caddy_fragment": "x"}, "manifest.caddy_fragment: pole spoza schematu 1"),
        (
            {
                "smoke": {
                    "ready": "/health/ready",
                    "login": False,
                    "probes": [],
                    "legacy_health": None,
                }
            },
            "manifest.smoke.ready",
        ),
        (
            {"smoke": {"health": None, "login": False, "public_probes": [], "legacy_health": None}},
            "manifest.smoke.public_probes",
        ),
        ({"version": "2026-1"}, "manifest.version"),
        ({"layer": "other"}, "manifest.layer"),
        ({"commit": "abc"}, "manifest.commit"),
        ({"artifact": {"file": "a", "sha256": "xyz", "size": 1}}, "manifest.artifact.sha256"),
        ({"artifact": {"file": "a", "sha256": SHA, "size": -1}}, "manifest.artifact.size"),
        ({"artifact": {"file": "a", "sha256": SHA, "size": True}}, "manifest.artifact.size"),
        ({"kinds": ["service", "robot"]}, "manifest.kinds[1]"),
        ({"packages": [{"ecosystem": "go"}]}, "manifest.packages[0].ecosystem"),
        ({"rollback_floor": "x"}, "manifest.rollback_floor"),
        ({"source": []}, "manifest.source: oczekiwano obiektu"),
        ({"kinds": "service"}, "manifest.kinds: oczekiwano listy"),
        ({"contracts": {"provides": [], "requires": {}}}, "manifest.contracts.provides"),
        ({"component": 7}, "manifest.component: oczekiwano typu str"),
    ],
)
def test_invalid_manifest_is_rejected(changes: dict, fragment: str) -> None:
    with pytest.raises(ManifestError) as error:
        validate_manifest(sample_manifest(**changes))
    assert fragment in str(error.value)
    assert error.value.exit_code == 1


def test_missing_field_is_reported() -> None:
    manifest = sample_manifest()
    del manifest["gate"]["tests"]["full_run"]
    with pytest.raises(ManifestError, match=r"manifest\.gate\.tests\.full_run: brak pola"):
        validate_manifest(manifest)


def test_not_an_object_is_rejected() -> None:
    with pytest.raises(ManifestError, match="oczekiwano obiektu"):
        validate_manifest([])


def test_version_has_utc_time_and_eight_commit_characters() -> None:
    version = new_version(COMMIT, datetime(2026, 11, 18, 14, 22, 33, tzinfo=UTC))
    assert version == "20261118-142233-9c0d11aa"
    assert valid_version(version)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
