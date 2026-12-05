# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_artifact_application.py
# Responsibility:   Implements test_artifact_application.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Artefakt aplikacji z częściami: jedna wersja z całego `kod/`, części w podkatalogach."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from nexus_releases.archive import unpack
from nexus_releases.artifact import BuildRequest, build_artifact
from nexus_releases.errors import ReleaseError

from .conftest import Environment, gate_report
from .helpers import git

ROOT = (
    'id = "home"\nrepository = "nexus-home"\nlayer = "foundation"\nkinds = []\nprofiles = []\n'
    'parts = ["konta", "strona"]\n'
)
PARTS = {
    "konta": 'id = "identity"\nrepository = "nexus-home"\nlayer = "foundation"\n'
    'kinds = ["service"]\nprofiles = ["python", "free"]\n',
    "strona": 'id = "website"\nrepository = "nexus-home"\nlayer = "foundation"\n'
    'kinds = ["web"]\nprofiles = ["web", "free"]\n',
}


def _application(root: Path) -> tuple[Path, str]:
    code = root / "nexus-home" / "kod"
    code.mkdir(parents=True)
    (code / "nexus-release.toml").write_text(ROOT, encoding="utf-8")
    (code / ".gitignore").write_text("gate-report.json\n", encoding="utf-8")
    for name, declaration in PARTS.items():
        (code / name).mkdir()
        (code / name / "nexus-release.toml").write_text(declaration, encoding="utf-8")
        (code / name / "app.py").write_text(f"print('{name}')\n", encoding="utf-8")
    git(code, "init", "-q", "-b", "main")
    git(code, "add", "-A")
    git(code, "commit", "-q", "-m", "aplikacja")
    return code, git(code, "rev-parse", "HEAD")


def _reports(code: Path, commit: str, **accounts: object) -> None:
    for name in PARTS:
        report = gate_report(commit, **(accounts if name == "konta" else {}))
        (code / name / "gate-report.json").write_text(json.dumps(report), encoding="utf-8")


def _build(environment: Environment, code: Path) -> Path:
    return build_artifact(
        BuildRequest(
            directory=code,
            report=None,
            incoming=environment.incoming,
            moment=datetime(2026, 11, 18, 14, 22, 33, tzinfo=UTC),
        )
    )


def test_application_with_parts_is_one_artifact(environment: Environment, tmp_path: Path) -> None:
    code, commit = _application(environment.root)
    _reports(code, commit)
    directory = _build(environment, code)
    assert directory.name == f"nexus-home--20261118-142233-{commit[:8]}"
    manifest = json.loads((directory / "manifest.json").read_text())
    assert manifest["component"] == "home"
    assert manifest["repository"] == "danaco-nexus-2.0/nexus-home"
    assert set(manifest["kinds"]) == {"service", "web"}
    files = tmp_path / "pliki"
    unpack(directory / manifest["artifact"]["file"], files)
    assert (files / "konta" / "app.py").read_text() == "print('konta')\n"
    assert (files / "strona" / "app.py").read_text() == "print('strona')\n"


def test_red_gate_of_one_part_blocks_the_application(environment: Environment) -> None:
    code, commit = _application(environment.root)
    _reports(code, commit, result="red")
    with pytest.raises(ReleaseError, match="kontrola jakości nie jest zielona"):
        _build(environment, code)


def test_missing_part_report_blocks_the_application(environment: Environment) -> None:
    code, commit = _application(environment.root)
    _reports(code, commit)
    (code / "strona" / "gate-report.json").unlink()
    with pytest.raises(ReleaseError, match="Brak raportu kontroli jakości części"):
        _build(environment, code)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
