# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_check_command.py
# Responsibility:   Implements test_check_command.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `check`: kod wyjścia i wydruk kontroli integralności."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import WERSJE as VERSIONS
from conftest import build_ecosystem
from nexus_releases.cli import main
from nexus_releases.storage import Store


def run(store: Store, *arguments: str) -> int:
    registry = store.wersje.parents[2]
    return main(["--releases", str(registry), "--locks", str(store.locks), *arguments])


def test_check_command_returns_code_1_on_byte_change(
    registry: Store, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(registry, "--component", "identity", "check") == 0
    assert "sprawdzone wersje: 3, niezgodne: 0" in capsys.readouterr().out

    file = registry.wersje / VERSIONS[0] / "files" / "app.py"
    file.write_text("zmiana\n")
    assert run(registry, "--component", "identity", "check") == 1
    output = capsys.readouterr().out
    assert f"apps/identity  {VERSIONS[0]}  internal-previous/2  BŁĄD" in output
    assert "niezgodne: 1" in output

    assert run(registry, "--all", "check", "--json") == 1
    rows = json.loads(capsys.readouterr().out)
    assert [(w["version"], w["ok"]) for w in rows] == [(VERSIONS[0], False), (VERSIONS[1], True), (VERSIONS[2], True)]


def test_check_for_ecosystem_and_all_outside_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    registry, locks = tmp_path / "releases", tmp_path / "locks"
    build_ecosystem(registry, locks, VERSIONS[0], {"components": {}})
    shared = ["--releases", str(registry), "--locks", str(locks)]
    assert main([*shared, "--ecosystem", "check"]) == 0
    assert "ecosystem" in capsys.readouterr().out
    assert main([*shared, "--all", "versions"]) == 2

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
