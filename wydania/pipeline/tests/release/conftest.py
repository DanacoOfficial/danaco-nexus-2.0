"""Repozytorium z commitem, raportem bramki, kluczami podpisu i ustawieniami przyjęcia."""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from nexus_releases.artifact import BuildRequest, build_artifact

from .helpers import PASSWORD, FakeGithub, git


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
id = "identity"
repository = "nexus-identity"
layer = "foundation"
kinds = ["service"]
profiles = ["python", "node", "free"]

[contracts.provides]
"identity.oidc" = "1.4.0"

[smoke]
health = "/health/ready"
login = false
"""


@dataclass
class Environment:
    root: Path
    repository: Path
    github: FakeGithub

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
            github=self.github,
            moment=moment or datetime(2026, 11, 18, 14, 22, 33, tzinfo=UTC),
        )
        return build_artifact(request)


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
def environment(tmp_path: Path) -> Iterator[Environment]:
    root = tmp_path / "work"
    repository = root / "repo"
    repository.mkdir(parents=True)
    (repository / "nexus-release.toml").write_text(RELEASE_TOML, encoding="utf-8")
    (repository / "app.py").write_text("print('identity')\n", encoding="utf-8")
    git(repository, "init", "-q", "-b", "main")
    git(repository, "add", "-A")
    git(repository, "commit", "-q", "-m", "stan początkowy")
    for name in ("work", "ready"):
        (root / "releases" / "incoming" / name).mkdir(parents=True)
    yield Environment(root, repository, FakeGithub())
    for directory, _, _ in os.walk(root):
        Path(directory).chmod(0o755)
