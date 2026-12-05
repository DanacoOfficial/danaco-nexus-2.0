# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_tool_versions.py
# Responsibility:   Implements test_check_tool_versions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Wersje narzędzi”: wersje interpretera i narzędzi."""

from __future__ import annotations

import pytest

from nexus_releases.gate.checks import tool_versions as module

from .conftest import check_notes, check_result

PYTHON_VALID = {
    ".python-version": "3.12\n",
    "pyproject.toml": '[project]\nname = "p"\nversion = "0"\nrequires-python = "==3.12.*"\n',
}
NODE_VALID = {
    ".nvmrc": "26.8.2\n",
    "package.json": '{"name": "p", "engines": {"node": ">=26 <27"}}',
}


def test_consistent_repository_is_green(create_repository, run_checks) -> None:
    repo = create_repository(PYTHON_VALID | NODE_VALID, ["python", "node"])
    report = run_checks(repo, 1)
    assert check_result(report, 1) == "green", check_notes(report, 1)


@pytest.mark.parametrize(
    ("change", "fragment"),
    [
        ({".python-version": "3.13\n"}, ".python-version"),
        (
            {"pyproject.toml": PYTHON_VALID["pyproject.toml"].replace("==3.12.*", ">=3.12,<3.13")},
            "requires-python",
        ),
        ({".python-version": "3.12.14\n"}, ".python-version"),
    ],
)
def test_python_violations(create_repository, run_checks, change, fragment) -> None:
    repo = create_repository(PYTHON_VALID | change, ["python"])
    report = run_checks(repo, 1)
    assert check_result(report, 1) == "red"
    assert fragment in check_notes(report, 1)


@pytest.mark.parametrize(
    ("change", "fragment"),
    [
        ({".nvmrc": "24\n"}, ".nvmrc"),
        ({"package.json": '{"engines": {"node": ">=24"}}'}, "engines.node"),
        ({"package.json": "{}"}, "engines.node"),
    ],
)
def test_node_violations(create_repository, run_checks, change, fragment) -> None:
    repo = create_repository(NODE_VALID | change, ["node"])
    report = run_checks(repo, 1)
    assert check_result(report, 1) == "red"
    assert fragment in check_notes(report, 1)


def test_missing_version_files(create_repository, run_checks) -> None:
    report = run_checks(create_repository({}, ["python", "node"]), 1)
    assert "jest `brak`" in check_notes(report, 1)


NODE_24_EXCEPTION = {".nvmrc": "24\n", "package.json": '{"engines": {"node": ">=24 <25"}}'}


@pytest.mark.parametrize(
    ("deadline", "expected_result", "fragment"),
    [
        ('until = "2999-01-01"\n', "green", ""),
        ("", "red", "bez terminu"),
        ('until = "2020-01-01"\n', "red", "wygasł"),
    ],
)
def test_node_exception_requires_deadline(
    create_repository, run_checks, deadline, expected_result, fragment
) -> None:
    extra = f'\n[node]\nmajor = "24"\n{deadline}'
    repo = create_repository(NODE_24_EXCEPTION, ["node"], extra)
    report = run_checks(repo, 1)
    assert check_result(report, 1) == expected_result, check_notes(report, 1)
    assert fragment in check_notes(report, 1)


@pytest.mark.parametrize(("version", "expected"), [("12.8.1", "green"), ("12.4.2", "red")])
def test_pnpm_compared_when_lockfile_exists(
    create_repository, run_checks, monkeypatch, version, expected
) -> None:
    real = module.tool_version
    monkeypatch.setattr(
        module,
        "tool_version",
        lambda program, directory: version if program == "pnpm" else real(program, directory),
    )
    files = NODE_VALID | {"pnpm-lock.yaml": "lockfileVersion: '9.0'\n"}
    report = run_checks(create_repository(files, ["node"]), 1)
    assert check_result(report, 1) == expected, check_notes(report, 1)


@pytest.mark.parametrize(
    ("package_manager", "expected"),
    [
        ("pnpm@12.8.1", "green"),
        ("pnpm@12.8.1+sha512.abc", "green"),
        ("pnpm@12.4.2", "red"),
        ("npm@11.0.0", "green"),
    ],
)
def test_package_manager_matches_tool_versions(
    create_repository, run_checks, package_manager, expected
) -> None:
    manifest = f'{{"engines": {{"node": ">=26 <27"}}, "packageManager": "{package_manager}"}}'
    report = run_checks(create_repository(NODE_VALID | {"package.json": manifest}, ["node"]), 1)
    assert check_result(report, 1) == expected, check_notes(report, 1)
    if expected == "red":
        assert "packageManager" in check_notes(report, 1)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
