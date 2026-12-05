# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/repository/test_first_pull_request.py
# Responsibility:   Implements test_first_pull_request.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Repozytorium próbne `trial`: szkielet z pierwszym PR przechodzi całą kontrolę jakości."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from nexus_releases.cli import main
from nexus_releases.gate.config import DEFAULT_TOOL_VERSIONS
from nexus_releases.gate.engine import run_gate
from nexus_releases.gate.result import GREEN, RED, Report

from .factory import IDENTITY, git

NPMRC = ".npmrc"
SEMGREP_RULES = (
    "rules:\n  - id: forbidden-eval\n    languages: [python]\n    severity: ERROR\n"
    "    message: eval jest zakazane\n    pattern: eval(...)\n"
)
FIRST_PULL_REQUEST = {
    "packages/core/core/__init__.py": "def add(a: int, b: int) -> int:\n    return a + b\n",
    "tests/test_core.py": (
        "from core import add\n\n\ndef test_add() -> None:\n    assert add(1, 2) == 3\n\n\n"
        "def test_add_negative() -> None:\n    assert add(-1, 1) == 0\n"
    ),
    "packages/numbers/numbers.mjs": "export const add = (a, b) => a + b;\n",
    "packages/numbers/numbers.test.mjs": (
        'import test from "node:test";\nimport assert from "node:assert";\n'
        'import { add } from "./numbers.mjs";\n\ntest("add", () => assert.equal(add(1, 2), 3));\n'
    ),
    "pytest.ini": "[pytest]\npythonpath = packages/core\n",
}


@pytest.fixture
def trial(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    rules = tmp_path / "rules.yaml"
    rules.write_text(SEMGREP_RULES, encoding="utf-8")
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_SEMGREP_CONFIGS", str(rules))
    directory = tmp_path / "nexus-trial"
    versions = _tool_versions(tmp_path / "tool-versions.toml")
    arguments = ["repository", "--tool-versions", str(versions)]
    arguments += ["create", "trial", "--directory", str(directory)]
    assert main(arguments) == 0
    return directory


def _tool_versions(file: Path) -> Path:
    """Funkcja tworzy `tool-versions.toml` z wersją `pnpm` zainstalowaną w środowisku testu."""
    installed = subprocess.run(
        ["pnpm", "--version"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    content = DEFAULT_TOOL_VERSIONS.read_text(encoding="utf-8")
    file.write_text(re.sub(r'(?m)^pnpm = "[^"]*"', f'pnpm = "{installed}"', content), "utf-8")
    return file


def _pull_request(directory: Path, files: dict[str, str]) -> None:
    git(directory, "checkout", "-q", "-b", "first-change")
    for name, text in files.items():
        (directory / name).parent.mkdir(parents=True, exist_ok=True)
        (directory / name).write_text(text, encoding="utf-8")
    git(directory, "add", "-A")
    git(directory, "commit", "-qm", "Pierwsza zmiana")


def _gate(directory: Path, tmp_path: Path) -> Report:
    return run_gate(
        directory, event="pr", local=True, tool_versions=tmp_path / "tool-versions.toml"
    )


def _red(report: Report) -> list[int]:
    return [entry.number for entry in report.checks if entry.result == RED]


def test_first_pull_request_passes_the_gate(trial: Path, tmp_path: Path) -> None:
    _pull_request(trial, FIRST_PULL_REQUEST)
    report = _gate(trial, tmp_path)
    assert _red(report) == []
    assert report.green
    assert next(c.result for c in report.checks if c.number == 2) == GREEN


def test_manual_managed_file_change_stops_the_gate(trial: Path, tmp_path: Path) -> None:
    edited = (trial / NPMRC).read_text(encoding="utf-8") + "# ręczna zmiana\n"
    _pull_request(trial, FIRST_PULL_REQUEST | {NPMRC: edited})
    assert _red(_gate(trial, tmp_path)) == [2]


def test_backend_directory_stops_the_gate(trial: Path, tmp_path: Path) -> None:
    _pull_request(trial, FIRST_PULL_REQUEST | {"backend/README.md": "# backend\n"})
    assert _red(_gate(trial, tmp_path)) == [2, 32]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
