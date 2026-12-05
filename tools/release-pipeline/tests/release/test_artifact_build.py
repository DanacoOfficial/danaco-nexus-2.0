# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_artifact_build.py
# Responsibility:   Implements test_artifact_build.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`artifact build`: przesyłka ze skrzynki, raport kontroli jakości i determinizm archiwum."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from nexus_releases import submission
from nexus_releases.errors import ReleaseError
from nexus_releases.manifest import validate_manifest

from .conftest import Environment, git


def test_build_creates_complete_submission_in_ready(environment: Environment) -> None:
    directory = environment.build()
    assert directory.parent == environment.incoming / "ready"
    assert (
        directory.name
        == "nexus-chat--20261118-142233-" + git(environment.repository, "rev-parse", "HEAD")[:8]
    )
    assert sorted(path.name for path in directory.iterdir()) == [
        "SHA256SUMS",
        "artifact.tar.zst",
        "gate-report.json",
        "manifest.json",
        "sbom.cdx.json",
    ]
    submission.verify_sums(directory)
    manifest = json.loads((directory / "manifest.json").read_text())
    validate_manifest(manifest)
    assert manifest["source"] == {"ref": "refs/heads/main", "pull_request": None, "preview": False}
    assert manifest["gate"]["tests"]["executed"] == 10
    assert manifest["gate"]["coverage"] == {"python": 93.5}
    assert list((environment.incoming / "work").iterdir()) == []


def test_archive_is_deterministic(environment: Environment, tmp_path: Path) -> None:
    first = environment.build()
    sha_first = json.loads((first / "manifest.json").read_text())["artifact"]["sha256"]
    for entry in first.iterdir():
        entry.unlink()
    first.rmdir()
    second = environment.build(moment=datetime(2026, 11, 18, 15, 0, 0, tzinfo=UTC))
    sha_second = json.loads((second / "manifest.json").read_text())["artifact"]["sha256"]
    assert sha_first == sha_second


def test_dirty_tree_is_refused(environment: Environment) -> None:
    (environment.repository / "app.py").write_text("zmiana\n")
    with pytest.raises(ReleaseError, match="nie jest czyste"):
        environment.build()
    assert list((environment.incoming / "ready").iterdir()) == []


@pytest.mark.parametrize(
    ("changes", "fragment"),
    [
        ({"result": "red"}, "nie jest zielona"),
        ({"event": "pr"}, "spoza `push`|przebiegu `push`"),
        ({"preview": True}, "podglądu"),
        ({"commit": "0" * 40}, "innego commita"),
    ],
)
def test_report_that_does_not_qualify_is_refused(
    environment: Environment, changes: dict, fragment: str
) -> None:
    with pytest.raises(ReleaseError, match=fragment):
        environment.build(report=environment.report(**changes))
    assert list((environment.incoming / "work").iterdir()) == []


def test_report_without_required_check_is_refused(environment: Environment) -> None:
    report = environment.report()
    data = json.loads(report.read_text())
    data["checks"] = [entry for entry in data["checks"] if entry["number"] != 17]
    report.write_text(json.dumps(data))
    with pytest.raises(ReleaseError, match="kontroli 17"):
        environment.build(report=report)


def test_lock_count_must_match_gate(environment: Environment) -> None:
    report = environment.report()
    data = json.loads(report.read_text())
    next(e for e in data["checks"] if e["number"] == 5)["counts"]["locks"] = 2
    report.write_text(json.dumps(data))
    with pytest.raises(ReleaseError, match="przeskanowała 2 blokad"):
        environment.build(report=report)


def test_artifact_is_built_only_from_main(environment: Environment) -> None:
    git(environment.repository, "checkout", "-q", "-b", "krok/x")
    environment.commit({"x.py": "x = 1\n"})
    with pytest.raises(ReleaseError, match="z gałęzi main"):
        environment.build()


def test_part_of_application_is_not_released_alone(environment: Environment) -> None:
    environment.commit(
        {
            "nexus-release.toml": (environment.repository / "nexus-release.toml")
            .read_text()
            .replace('id = "chat"', 'id = "identity"')
            .replace("nexus-chat", "nexus-home")
            .replace('layer = "free"', 'layer = "foundation"')
        }
    )
    with pytest.raises(ReleaseError, match="częścią aplikacji nexus-home"):
        environment.build()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
