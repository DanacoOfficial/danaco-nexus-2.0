# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_osv.py
# Responsibility:   Implements test_check_osv.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Podatności zależności”: podatności zależności (osv-scanner)."""

from __future__ import annotations

import json
import socket

import pytest

from nexus_releases.gate.checks import dependencies
from nexus_releases.gate.run import CommandResult

from .conftest import check_notes, check_result

EMPTY_UV_LOCK = (
    'version = 1\nrequires-python = "==3.12.*"\n\n[[package]]\nname = "p"\nversion = "0"\n'
    'source = { virtual = "." }\n'
)
LODASH = {
    "name": "x",
    "lockfileVersion": 3,
    "packages": {
        "": {"name": "x", "dependencies": {"lodash": "4.17.15"}},
        "node_modules/lodash": {
            "version": "4.17.15",
            "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.15.tgz",
            "integrity": "sha512-8xOcRHvCjnocdS5cpwXQXVzmmh5e5+saE2QGoeQmbKmRS6J3VQppPOIt0MnmE+4xlZoumy0GPG0D0MVIQbNA1A==",
        },
    },
}
SAFE = {
    "name": "x",
    "lockfileVersion": 3,
    "packages": {"": {"name": "x"}},
}


def _osv_network() -> bool:
    try:
        socket.create_connection(("api.osv.dev", 443), timeout=5).close()
    except OSError:
        return False
    return True


needs_network = pytest.mark.skipif(not _osv_network(), reason="brak dostępu do api.osv.dev")


@needs_network
def test_vulnerability_in_second_lockfile(create_repository, run_checks) -> None:
    files = {"a/uv.lock": EMPTY_UV_LOCK, "b/package-lock.json": json.dumps(LODASH)}
    report = run_checks(create_repository(files), 5)
    assert check_result(report, 5) == "red"
    assert report.checks[0].counts["locks"] == 2
    assert report.checks[0].counts["vulnerabilities"] >= 1


@needs_network
def test_clean_lockfiles(create_repository, run_checks) -> None:
    files = {"a/uv.lock": EMPTY_UV_LOCK, "b/package-lock.json": json.dumps(SAFE)}
    report = run_checks(create_repository(files), 5)
    assert check_result(report, 5) == "green", check_notes(report, 5)
    assert report.checks[0].counts == {"locks": 2, "vulnerabilities": 0}


def test_missing_lockfiles_to_not_require_scanner(create_repository, run_checks) -> None:
    report = run_checks(create_repository({}), 5)
    assert check_result(report, 5) == "green"
    assert report.checks[0].counts["locks"] == 0


@pytest.mark.parametrize(
    ("exception", "fragment"),
    [
        ('id = "GHSA-x"\nreason = "przeglad"\nignoreUntil = 2999-01-01\n', None),
        ('id = "GHSA-x"\nreason = "przeglad"\n', "bez `ignoreUntil`"),
        ('id = "GHSA-x"\nignoreUntil = 2999-01-01\n', "bez `reason`"),
        ('id = "GHSA-x"\nreason = "stary"\nignoreUntil = 2020-01-01\n', "po terminie"),
    ],
)
def test_exceptions_require_reason_and_deadline(
    create_repository, run_checks, exception, fragment
) -> None:
    repo = create_repository({"osv-scanner.toml": f"[[IgnoredVulns]]\n{exception}"})
    report = run_checks(repo, 5)
    if fragment is None:
        assert check_result(report, 5) == "green", check_notes(report, 5)
    else:
        assert check_result(report, 5) == "red"
        assert fragment in check_notes(report, 5)


def test_scanned_file_count_must_match_lockfile_count(
    create_repository, run_checks, monkeypatch
) -> None:
    monkeypatch.setattr(
        dependencies,
        "run_command",
        lambda *_a, **_k: CommandResult(0, "Scanned /x/a/uv.lock file and found 0 packages\n"),
    )
    files = {"a/uv.lock": EMPTY_UV_LOCK, "b/uv.lock": EMPTY_UV_LOCK}
    report = run_checks(create_repository(files), 5)
    assert check_result(report, 5) == "red"
    assert "przeskanowano 1 z 2" in check_notes(report, 5)


def test_tool_error_is_red(create_repository, run_checks, monkeypatch) -> None:
    monkeypatch.setattr(
        dependencies,
        "run_command",
        lambda *_a, **_k: CommandResult(127, "brak programu: osv-scanner"),
    )
    report = run_checks(create_repository({"uv.lock": EMPTY_UV_LOCK}), 5)
    assert "kodem 127" in check_notes(report, 5)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
