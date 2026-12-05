# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Repozytorium z commitem, raportem kontroli jakości, kluczami podpisu i ustawieniami przyjęcia."""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from nexus_releases import submission
from nexus_releases.artifact import BuildRequest, build_artifact
from nexus_releases.events import ReleaseLog
from nexus_releases.intake import IntakeSettings, default_checks
from nexus_releases.intake_checks import CheckSettings
from nexus_releases.seal import seal

from .helpers import PASSWORD, git


def gate_report(head: str, **changes: Any) -> dict[str, Any]:
    def entry(number: int, **counts: Any) -> dict[str, Any]:
        return {
            "number": number,
            "name": f"k{number}",
            "tool": "t",
            "tool_version": "1",
            "result": "green",
            "counts": counts,
            "time_s": 0.1,
            "notes": [],
        }

    report = {
        "schema": "https://danaco-nexus.pl/schematy/gate-report/1.json",
        "profiles": ["python"],
        "event": "push",
        "preview": False,
        "commit": head,
        "free_list_version": "x",
        "result": "green",
        "checks": [
            entry(3, findings=0),
            entry(5, locks=0, vulnerabilities=0),
            entry(16, passed=10, full_run=True, testmon=False),
            entry(17, collected=10, deselected=0, executed=10),
            entry(18, coverage_python=93.5),
            entry(25),
            entry(26, components=2),
        ],
    }
    return report | changes


RELEASE_TOML = """\
id = "chat"
repository = "nexus-chat"
layer = "free"
kinds = ["service"]
profiles = ["python", "node", "free"]

[contracts.provides]
"chat.api" = "1.4.0"

[smoke]
health = "/health/ready"
login = false
"""


@dataclass
class Environment:
    root: Path
    repository: Path
    settings: IntakeSettings

    @property
    def incoming(self) -> Path:
        return self.root / "releases" / "incoming"

    @property
    def releases(self) -> Path:
        return self.root / "releases"

    def commit(self, files: dict[str, str], message: str = "zmiana") -> str:
        for name, content in files.items():
            file = self.repository / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(content, encoding="utf-8")
        git(self.repository, "add", "-A")
        git(self.repository, "commit", "-q", "-m", message)
        return git(self.repository, "rev-parse", "HEAD")

    def report(self, **changes: Any) -> Path:
        commit = git(self.repository, "rev-parse", "HEAD")
        file = self.root / "gate-report.json"
        file.write_text(json.dumps(gate_report(commit, **changes)), encoding="utf-8")
        return file

    def build(self, moment: datetime | None = None, report: Path | None = None) -> Path:
        request = BuildRequest(
            directory=self.repository,
            report=report or self.report(),
            incoming=self.incoming,
            moment=moment or datetime(2026, 11, 18, 14, 22, 33, tzinfo=UTC),
        )
        return build_artifact(request)

    def events(self) -> list[dict[str, Any]]:
        file = self.releases / "log" / "events.jsonl"
        return [json.loads(line) for line in file.read_text().splitlines()] if file.exists() else []


def _seal_in_tests(releases: Path) -> Callable[[str | None, str], None]:
    def sealer(component: str | None, version: str) -> None:
        seal.seal(releases, component, version, owner=None)

    return sealer


def _prepare_in_tests(releases: Path) -> Callable[[str], None]:
    def preparer(component: str) -> None:
        seal.prepare(releases, component, owner=None)

    return preparer


def _discard(path: Path) -> None:
    for directory, _, _ in os.walk(path):
        Path(directory).chmod(0o755)
    import shutil

    shutil.rmtree(path)


@pytest.fixture(scope="session")
def key_pair(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path, Path]:
    directory = tmp_path_factory.mktemp("cosign")
    subprocess.run(
        ["cosign", "generate-key-pair"],
        cwd=directory,
        check=True,
        capture_output=True,
        env={**os.environ, "COSIGN_PASSWORD": PASSWORD},
    )
    password = directory / "password"
    password.write_text(PASSWORD + "\n")
    return directory / "cosign.key", directory / "cosign.pub", password


@pytest.fixture
def environment(tmp_path: Path, key_pair: tuple[Path, Path, Path]) -> Iterator[Environment]:
    key, public, password = key_pair
    root = tmp_path / "work"
    sources = root / "sources"
    repository = sources / "nexus-chat"
    repository.mkdir(parents=True)
    (repository / "nexus-release.toml").write_text(RELEASE_TOML, encoding="utf-8")
    (repository / "app.py").write_text("print('chat')\n", encoding="utf-8")
    git(repository, "init", "-q", "-b", "main")
    git(repository, "add", "-A")
    git(repository, "commit", "-q", "-m", "stan początkowy")
    releases = root / "releases"
    for name in ("work", "ready"):
        (releases / "incoming" / name).mkdir(parents=True)
    (releases / "log").mkdir()
    checks: CheckSettings = default_checks(releases, sources, None)
    settings = IntakeSettings(
        releases=releases,
        locks=root / "locks",
        key=key,
        password_file=password,
        public_key=public,
        checks=checks,
        log=ReleaseLog(releases / "log"),
        sealer=_seal_in_tests(releases),
        preparer=_prepare_in_tests(releases),
        discard=_discard,
        lock_wait_s=1,
    )
    yield Environment(root, repository, settings)
    for directory, _, _ in os.walk(root):
        Path(directory).chmod(0o755)


def rewrite_submission(directory: Path, mutate: Callable[[dict[str, Any]], None]) -> None:
    """Zmienia manifest przesyłki i przelicza SHA256SUMS, żeby sprawdzić kontrolę, nie sumy."""
    file = directory / submission.MANIFEST_FILE
    manifest = json.loads(file.read_text(encoding="utf-8"))
    mutate(manifest)
    file.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    submission.write_sums(directory)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
