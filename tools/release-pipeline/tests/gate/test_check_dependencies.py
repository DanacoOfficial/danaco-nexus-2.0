# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_dependencies.py
# Responsibility:   Implements test_check_dependencies.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Blokady zależności aktualne”: blokady zależności aktualne."""

from __future__ import annotations

from pathlib import Path

import pytest

from .conftest import check_notes, check_result, generate

PYPROJECT = '[project]\nname = "p"\nversion = "{version}"\nrequires-python = "==3.12.*"\ndependencies = []\n'
PACKAGE_JSON = '{{"name": "p", "version": "1.0.0", "private": true{extra}}}'


@pytest.fixture
def uv_lock(tmp_path: Path) -> str:
    files = {"pyproject.toml": PYPROJECT.format(version="0"), ".python-version": "3.12\n"}
    return generate(tmp_path / "gen-uv", ["uv", "lock"], files, "uv.lock")


@pytest.fixture
def pnpm_lock(tmp_path: Path) -> str:
    files = {"package.json": PACKAGE_JSON.format(extra="")}
    command = ["pnpm", "install", "--lockfile-only"]
    return generate(tmp_path / "gen-pnpm", command, files, "pnpm-lock.yaml")


def test_uv_lock_current_and_outdated(create_repository, run_checks, uv_lock: str) -> None:
    files = {
        "pyproject.toml": PYPROJECT.format(version="0"),
        ".python-version": "3.12\n",
        "uv.lock": uv_lock,
    }
    report = run_checks(create_repository(files, ["python"]), 4)
    assert check_result(report, 4) == "green", check_notes(report, 4)
    assert report.checks[0].counts["checked"] == 1
    files["pyproject.toml"] = PYPROJECT.format(version="1")
    report = run_checks(create_repository(files, ["python"]), 4)
    assert check_result(report, 4) == "red"
    assert "uv lock --check" in check_notes(report, 4)


def test_pnpm_lock_current_and_outdated(create_repository, run_checks, pnpm_lock: str) -> None:
    files = {"package.json": PACKAGE_JSON.format(extra=""), "pnpm-lock.yaml": pnpm_lock}
    report = run_checks(create_repository(files, ["node"]), 4)
    assert check_result(report, 4) == "green", check_notes(report, 4)
    dependency = ', "dependencies": {"is-number": "7.0.0"}'
    files["package.json"] = PACKAGE_JSON.format(extra=dependency)
    report = run_checks(create_repository(files, ["node"]), 4)
    assert check_result(report, 4) == "red"
    assert "pnpm install --frozen-lockfile" in check_notes(report, 4)


def test_lockfile_outside_profile_is_not_checked(create_repository, run_checks) -> None:
    files = {"pyproject.toml": "zepsute", "uv.lock": "zepsute"}
    report = run_checks(create_repository(files, ["shell", "node"]), 4)
    assert check_result(report, 4) == "green"
    assert report.checks[0].counts["checked"] == 0


def test_check_skipped_without_language_profiles(create_repository, run_checks) -> None:
    assert check_result(run_checks(create_repository({}, ["shell"]), 4), 4) == "skipped"


def test_go_mod_verify(create_repository, run_checks) -> None:
    files = {"go.mod": "module example.org/p\n\ngo 1.22\n"}
    report = run_checks(create_repository(files, ["go"]), 4)
    assert check_result(report, 4) == "green", check_notes(report, 4)
    files["go.mod"] = "to nie jest go.mod\n"
    assert check_result(run_checks(create_repository(files, ["go"]), 4), 4) == "red"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
