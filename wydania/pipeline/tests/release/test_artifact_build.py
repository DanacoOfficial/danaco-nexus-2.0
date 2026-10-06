"""`artifact build`: przesyłka ze skrzynki, raport bramki i determinizm archiwum."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from nexus_releases import submission
from nexus_releases.errors import BladWydania
from nexus_releases.manifest import validate_manifest

from .conftest import Environment, git


def test_build_creates_complete_submission_in_ready(environment: Environment) -> None:
    directory = environment.build()
    assert directory.parent == environment.incoming / "ready"
    assert (
        directory.name
        == "nexus-identity--20261118-142233-" + git(environment.repository, "rev-parse", "HEAD")[:8]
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
    assert manifest["source"] == {"ref": "refs/heads/main", "pull_request": 41, "preview": False}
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
    with pytest.raises(BladWydania, match="nie jest czyste"):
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
    with pytest.raises(BladWydania, match=fragment):
        environment.build(report=environment.report(**changes))
    assert list((environment.incoming / "work").iterdir()) == []


def test_report_without_required_check_is_refused(environment: Environment) -> None:
    report = environment.report()
    data = json.loads(report.read_text())
    data["checks"] = [entry for entry in data["checks"] if entry["number"] != 17]
    report.write_text(json.dumps(data))
    with pytest.raises(BladWydania, match="kontroli 17"):
        environment.build(report=report)


def test_lock_count_must_match_gate(environment: Environment) -> None:
    report = environment.report()
    data = json.loads(report.read_text())
    next(e for e in data["checks"] if e["number"] == 5)["counts"]["locks"] = 2
    report.write_text(json.dumps(data))
    with pytest.raises(BladWydania, match="przeskanowała 2 blokad"):
        environment.build(report=report)


def test_commit_outside_merged_pull_request_gets_null_in_manifest(environment: Environment) -> None:
    environment.github.number = None
    directory = environment.build()
    manifest = json.loads((directory / "manifest.json").read_text())
    assert manifest["source"]["pull_request"] is None
