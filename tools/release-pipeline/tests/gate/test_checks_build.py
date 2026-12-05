# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_checks_build.py
# Responsibility:   Implements test_checks_build.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole „Budowa”, „Skan artefaktu” i „SBOM”: budowa, skan artefaktu i SBOM."""

from __future__ import annotations

from nexus_releases.gate.checks import build

from .conftest import check_notes, check_result

UV_LOCK = (
    'version = 1\nrequires-python = "==3.12.*"\n\n[[package]]\nname = "requests"\nversion = "2.0.0"\n'
    'source = { registry = "https://pypi.org/simple" }\n'
)


def build_section(command: str, include: str = "") -> str:
    include_line = f"include = [{include}]\n" if include else ""
    return f'\n[build]\ncommand = "{command}"\n{include_line}'


def test_build_without_command_is_skipped(create_repository, run_checks) -> None:
    assert check_result(run_checks(create_repository({"a": "x\n"}), 24), 24) == "skipped"


def test_build_green(create_repository, run_checks) -> None:
    repo = create_repository({"a": "x\n"}, ["shell"], build_section("true"))
    assert check_result(run_checks(repo, 24), 24) == "green"


def test_build_with_error(create_repository, run_checks) -> None:
    repo = create_repository({"a": "x\n"}, ["shell"], build_section("false"))
    report = run_checks(repo, 24)
    assert check_result(report, 24) == "red"
    assert "kod 1" in check_notes(report, 24)


def test_build_changing_tree(create_repository, run_checks) -> None:
    repo = create_repository({"a": "x\n"}, ["shell"], build_section("touch result.bin"))
    report = run_checks(repo, 24)
    assert check_result(report, 24) == "red"
    assert "result.bin" in check_notes(report, 24)


def test_build_in_directory_ignored(create_repository, run_checks) -> None:
    files = {".gitignore": "dist/\n", "a": "x\n"}
    repo = create_repository(files, ["shell"], build_section("mkdir dist"))
    assert check_result(run_checks(repo, 24), 24) == "green"


def test_scan_artifact_only_on_push(create_repository, run_checks) -> None:
    repo = create_repository({"requirements.txt": "requests==2.0.0\n"})
    assert check_result(run_checks(repo, 25, 26, event="pr"), 25) == "skipped"


def test_scan_artifact_finds_vulnerability(create_repository, run_checks) -> None:
    repo = create_repository({"requirements.txt": "requests==2.0.0\n"})
    report = run_checks(repo, 25, event="push")
    assert check_result(report, 25) == "red"
    assert "requests" in check_notes(report, 25)


def test_scan_artifact_clean(create_repository, run_checks) -> None:
    repo = create_repository({"a.txt": "nic\n"})
    report = run_checks(repo, 25, event="push")
    assert check_result(report, 25) == "green", check_notes(report, 25)


def test_artifact_with_include_skips_rest(create_repository, run_checks) -> None:
    files = {"requirements.txt": "requests==2.0.0\n", "code/a.txt": "nic\n"}
    repo = create_repository(files, ["shell"], build_section("true", '"code/"'))
    assert check_result(run_checks(repo, 25, event="push"), 25) == "green"


def test_include_with_missing_path(create_repository, run_checks) -> None:
    repo = create_repository({"a": "x\n"}, ["shell"], build_section("true", '"missing/"'))
    report = run_checks(repo, 25, event="push")
    assert check_result(report, 25) == "red"
    assert "brak ścieżki" in check_notes(report, 25)


def test_sbom_contains_components(create_repository, run_checks) -> None:
    repo = create_repository({"requirements.txt": "requests==2.0.0\n", "uv.lock": UV_LOCK})
    report = run_checks(repo, 26, event="push")
    assert check_result(report, 26) == "green", check_notes(report, 26)
    assert report.checks[0].counts["components"] >= 1


def test_sbom_empty_with_non_empty_lockfile(create_repository, run_checks, monkeypatch) -> None:
    monkeypatch.setattr(build, "_component_count", lambda _file: 0)
    repo = create_repository({"requirements.txt": "requests==2.0.0\n", "uv.lock": UV_LOCK})
    report = run_checks(repo, 26, event="push")
    assert check_result(report, 26) == "red"
    assert "bez komponentów" in check_notes(report, 26)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
