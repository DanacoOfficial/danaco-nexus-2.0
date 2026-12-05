# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_artifact_parts.py
# Responsibility:   Implements test_artifact_parts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Blokady, pakiety zużywane i pakiety `[[packages]]` artefaktu."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus_releases.artifact_files import consumed_packages, lock_files
from nexus_releases.artifact_packages import build_packages
from nexus_releases.errors import ReleaseError

from .helpers import git

ROOT = Path(__file__).resolve().parents[4]


def test_lock_files_and_consumed_packages(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "uv.lock").write_text(
        'version = 1\n[[package]]\nname = "nexus-api-contracts"\nversion = "1.0.0"\n'
        'source = { registry = "http://python-index.example.test/simple" }\n'
        '[[package]]\nname = "requests"\nversion = "2.0.0"\nsource = { registry = "https://pypi.org/simple" }\n'
    )
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "x")
    published = tmp_path / "published.jsonl"
    row = {
        "ecosystem": "python",
        "name": "nexus-api-contracts",
        "version": "1.0.0",
        "integrity": None,
        "sha256": "e" * 64,
        "layer": "foundation",
        "withdrawn": False,
    }
    published.write_text(json.dumps(row) + "\n")
    assert [file.name for file in lock_files(repo)] == ["uv.lock"]
    assert consumed_packages(repo, published) == [
        {
            "ecosystem": "python",
            "name": "nexus-api-contracts",
            "version": "1.0.0",
            "sha256": "e" * 64,
            "integrity": None,
        }
    ]
    assert consumed_packages(repo, None) == []


def test_build_packages_rejects_incomplete_declaration(tmp_path: Path) -> None:
    with pytest.raises(ReleaseError, match="wymagane"):
        build_packages(tmp_path, [{"ecosystem": "go"}], tmp_path / "out")


def test_build_python_package_from_workspace_member(tmp_path: Path) -> None:
    out = tmp_path / "packages"
    out.mkdir()
    entries = build_packages(
        ROOT, [{"ecosystem": "python", "path": "packages/events-python"}], out
    )
    assert entries[0]["name"] == "nexus-events"
    assert (tmp_path / "packages" / Path(entries[0]["file"]).name).is_file()
    assert [p.name for p in out.iterdir() if p.is_dir()] == []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
